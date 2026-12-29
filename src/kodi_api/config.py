# -*- coding: utf-8 -*-
# Copyright 2023 WebEye
#
import json
import os
import sys

def getDefaultConfigPath():
    if sys.platform == "linux" or sys.platform == "linux2":
        return '/etc/kodi-api/'

    elif sys.platform == "darwin":
        # MAC OS X
        return None

    elif sys.platform == "win32":
        return 'C:\\python\\etc\\kodi-api\\'

    return None

def getDefaultLogFile():
    if sys.platform == "linux" or sys.platform == "linux2":
        return '/var/log/kodi_api.log'

    elif sys.platform == "darwin":
        # MAC OS X
        return None

    elif sys.platform == "win32":
        return 'C:\\python\\log\\kodi_api.log'

    return None

def getConfig(configPath):
    _config = {}
    _configPath = configPath

    if _configPath is None:
        return None

    _configFile = _configPath + '/kodi_api.config'

    if os.path.isfile(_configFile):
        with open(_configFile) as json_data_file:
            _config = json.load(json_data_file)

    if _config is None:
        return None

    if 'log' not in _config:
        _config['log'] = {}

    if 'level' not in _config['log']:
        _config['log']['level'] = "INFO"

    if 'filename' not in _config['log']:
        _config['log']['filename'] = getDefaultLogFile()

    if 'api' not in _config:
        _config['api'] = {}

    if 'host' not in _config['api']:
        _config['api']['host'] = "0.0.0.0"

    if 'port' not in _config['api']:
        _config['api']['port'] = 8443

    if 'certfile' not in _config['api']:
        _config['api']['certfile'] = _configPath + '/kodi_api.pem'

    if not os.path.isfile(_config['api']['certfile']):
        _config['api']['certfile'] = None

    if 'keyfile' not in _config['api']:
        _config['api']['keyfile'] = _configPath + '/kodi_api.key'

    if not os.path.isfile(_config['api']['keyfile']):
        _config['api']['keyfile'] = None

    if 'xbmc' not in _config:
        _config['xbmc'] = {}
    for item in _config['xbmc'].values():
        if 'eventport' not in item:
            item['eventport'] = 9777

        if 'webport' not in item:
            item['webport'] = 8080

        if 'keysleeptime' not in item:
            item['keysleeptime'] = 30

    _config['mappings'] = {}

    return _config

def get_mappingPath(configPath):
    mappingPath = os.fsencode(os.path.join(configPath, 'mappings'))

    if not os.path.isdir(mappingPath):
        return None

    return mappingPath

def read_mapping(mappingPath, name):
    for file in os.listdir(mappingPath):
        filename = os.fsdecode(os.path.join(mappingPath, file))
        if os.path.isfile(filename):
            with open(filename) as json_data_file:
                mapping = json.load(json_data_file)

        if mapping is None:
            continue

        if 'name' not in mapping:
            continue

        if 'mapping' not in mapping:
            continue

        if mapping['name'] == name:
            return mapping['mapping']

    return None

