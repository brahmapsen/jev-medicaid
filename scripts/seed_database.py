"""Explicit seed/reset command; requires an administrative key."""
import argparse
from sqlalchemy.orm import Session
from app.core.config import Settings
from app.db.session import make_engine
from app.db.seed import seed_database

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--reset',action='store_true',help='Reset only the known CoverageSignal synthetic cases; preserve audit and rules.')
    args=parser.parse_args()
    settings=Settings()
    if not settings.demo_mode:
        raise SystemExit("Only synthetic demo mode is supported.")
    if not settings.admin_api_key.get_secret_value():
        raise SystemExit('Set ADMIN_API_KEY to enable explicit administrative seed/reset operations.')
    engine=make_engine(settings,migration=True)
    try:
        with Session(engine) as session,session.begin(): seed_database(session,settings.demo_reference_date,reset=args.reset)
    finally: engine.dispose()
    print('Seeded 32 synthetic CoverageSignal cases.')
