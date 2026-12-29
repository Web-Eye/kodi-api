# -*- coding: utf-8 -*-
# Copyright 2026 WebEye


import logging
from quart import Quart

from kodi_api.clients.kodi_client import KodiClient
from kodi_api.config import getConfig, getDefaultConfigPath, read_mapping, get_mappingPath
from kodi_api.routes.misc import misc_bp
from kodi_api.routes.kodi import kodi_bp


def create_app():

    configPath = getDefaultConfigPath()
    mappingPath = get_mappingPath(configPath)
    config = getConfig(configPath)

    logger = logging.getLogger('kodi-api')
    _log_handler = logging.FileHandler(config['log']['filename'])
    _str_log_level = config['log']['level']
    _log_level = getattr(logging, _str_log_level)
    logger.setLevel(_log_level)
    _log_handler.setLevel(_log_level)

    _log_format = logging.Formatter('%(asctime)s - %(levelname)-8s - %(message)s')
    _log_handler.setFormatter(_log_format)
    logger.addHandler(_log_handler)

    app = Quart(__name__)
    app.config.update(config)
    app.logger = logger

    app.register_blueprint(misc_bp, url_prefix="/api/misc")
    app.register_blueprint(kodi_bp, url_prefix='/api/kodi')

    @app.before_serving
    async def startup():
        logger.info('Initializing Kodi API')
        for name, item in config['xbmc'].items():
            item['kodi_client'] = KodiClient(name=name, ip=item['host'], eventport=item['eventport'], webport=item['webport'], keysleeptime=item['keysleeptime'],  logger=logger)
            if item['mapping'] not in config['mappings'].keys():
                if mappingPath is not None:
                    config['mappings'][item['mapping']] = read_mapping(mappingPath, item['mapping'])

    @app.after_serving
    async def shutdown():
        logger.info('Shutting down')
        for item in app.config['xbmc'].values():
            client = item['kodi_client']
            await client.stop()

    return app

app = create_app()


if __name__ == '__main__':
    certfile = app.config['api']['certfile']
    keyfile = app.config['api']['keyfile']

    if certfile and keyfile:
        app.run(
            host=app.config['api']['host'],
            port=app.config['api']['port'],
            certfile=certfile,
            keyfile=keyfile,
            debug=(app.logger.level == logging.DEBUG)
        )
    else:
        app.run(
            host=app.config['api']['host'],
            port=app.config['api']['port'],
            debug=(app.logger.level == logging.DEBUG)
        )
