"""Request correlation, bounded bodies and content-free structured request logs."""
import json
import logging
import time
from uuid import uuid4
from fastapi import HTTPException
from starlette.responses import JSONResponse
from app.core.observability import request_id

logger=logging.getLogger('coveragesignal.requests')
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler=logging.StreamHandler()
    handler.setFormatter(logging.Formatter('%(message)s'))
    logger.addHandler(handler)
logger.propagate=False


class RequestMiddleware:
    def __init__(self,app,max_bytes):
        self.app=app;self.max_bytes=max_bytes

    async def __call__(self,scope,receive,send):
        if scope['type']!='http': return await self.app(scope,receive,send)
        identifier=str(uuid4());token=request_id.set(identifier);start=time.monotonic();received=0;status=500;started=False
        async def wrapped_send(message):
            nonlocal status,started
            if message['type']=='http.response.start':
                started=True;status=message['status']
                message['headers']=list(message.get('headers',[]))+[(b'x-request-id',identifier.encode()),(b'x-content-type-options',b'nosniff'),(b'cache-control',b'no-store')]
            await send(message)
        async def bounded_receive():
            nonlocal received
            message=await receive()
            if message['type']=='http.request':
                received+=len(message.get('body',b''))
                if received>self.max_bytes: raise HTTPException(413,detail={'code':'request_too_large','message':'Request exceeds the demo upload limit.'})
            return message
        try:
            length=dict(scope.get('headers',[])).get(b'content-length')
            if length:
                try: too_large=int(length)>self.max_bytes or int(length)<0
                except ValueError:
                    return await JSONResponse(status_code=400,content={'detail':{'code':'invalid_content_length','message':'Invalid Content-Length.'}})(scope,receive,wrapped_send)
                if too_large:
                    return await JSONResponse(status_code=413,content={'detail':{'code':'request_too_large','message':'Request exceeds the demo upload limit.'}})(scope,receive,wrapped_send)
            await self.app(scope,bounded_receive,wrapped_send)
        except HTTPException as exc:
            if started: raise
            await JSONResponse(status_code=exc.status_code,content={'detail':exc.detail})(scope,receive,wrapped_send)
        finally:
            route=scope.get('route')
            logger.info(json.dumps({'event':'request_completed','requestId':identifier,'method':scope['method'],'route':getattr(route,'path','unmatched'),'status':status,'durationMs':round((time.monotonic()-start)*1000,2)}))
            request_id.reset(token)
