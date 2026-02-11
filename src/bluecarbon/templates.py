MAIN_PY_TEMPLATE = '''\
import functions_framework
from flask import Request


@functions_framework.http
def run_job(request: Request) -> str:
    """HTTP Cloud Function entry point."""
    return "Hello from {func_name}!"
'''

REQUIREMENTS_TXT_TEMPLATE = "functions-framework==3.*\n"
