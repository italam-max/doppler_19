#!/bin/bash
sleep $(( $(TZ=America/Mexico_City date -d '21:00' +%s) - $(date +%s) ))
odoo-bin shell --no-http < ~/data/compresion_masiva/masivo.py 2>&1 | grep -E 'INICIO|FIN|ok |Traceback|Error'
