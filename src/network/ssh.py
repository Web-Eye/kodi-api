# -*- coding: utf-8 -*-
# Copyright 2026 WebEye
import paramiko


class SSH:

    @staticmethod
    def execute_sudo_command(host, port, username, password, sudo_password, command, logger, receive_exit_status = True):
        with paramiko.SSHClient() as client:
            try:
                client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
                client.connect(
                    hostname=host,
                    port=port,
                    username=username,
                    password=password,
                    timeout=10
                )

                logger.debug(f'SSH connected to {host}:{port}')
                stdin, stdout, stderr = client.exec_command(command)
                stdin.write(f'{sudo_password}\n')
                stdin.flush()

                stdin.channel.shutdown_write()
                exit_code = 0

                if receive_exit_status:
                    exit_code = stdout.channel.recv_exit_status()
                    error = stderr.read().decode().strip()

                    if exit_code != 0:
                        logger.error(f'SSH command failed ({exit_code}): {error}')

                if exit_code == 0:
                    logger.debug(f'SSH command succeeded: {host}:{port}')
                    return True

                return False

            except Exception:
                logger.exception(f'SSH execution failed on {host}')

        return False
