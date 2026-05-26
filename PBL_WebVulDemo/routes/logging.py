from flask import Blueprint, request
import logging

log_injection_bp = Blueprint('log_injection', __name__)

logger = logging.getLogger('log_injection_logger')
handler = logging.FileHandler('log_injection.log')
logger.addHandler(handler)
logger.setLevel(logging.INFO)

@log_injection_bp.route('/log_injection_example')
def log_injection_example():
    name = request.args.get('name', '')
    logger.info("User input received: " + name)
    return f'Logged input: {name}'
