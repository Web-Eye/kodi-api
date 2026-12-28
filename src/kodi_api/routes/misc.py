# -*- coding: utf-8 -*-
# Copyright 2026 WebEye


from quart import Blueprint

misc_bp = Blueprint("misc", __name__)

@misc_bp.get("/helloworld")
async def hello_world():
    # current_app.logger.info('Request: hello world')

    return {'status': 'ok'}