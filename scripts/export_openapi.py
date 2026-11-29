"""Export executable contracts without provider calls or a DB connection."""
import json
from pathlib import Path
from app.core.config import Settings
from app.main import create_app

if __name__=='__main__':
    app=create_app(Settings(_env_file=None,database_url=None,app_environment='local',jev_mode='disabled',openai_mode='disabled'))
    path=Path('docs/openapi.json')
    path.write_text(json.dumps(app.openapi(),indent=2)+'\n')
    print(f'Exported {len(app.openapi()["paths"])} paths to {path}')
