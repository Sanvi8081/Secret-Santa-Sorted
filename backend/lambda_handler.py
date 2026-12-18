from mangum import Mangum

from app.main import app

# Lambda handler setting: lambda_handler.handler
handler = Mangum(app, lifespan="off")
