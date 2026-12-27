#!/usr/bin/env python
#
#   Helper script to read and process base64 frames from sondehub JSON data
#
import base64
import codecs
import json
import logging


def read_sondehub_json(filename):
    """
    Attempt to read a file containing lines of hexadecimal data, suffixed with CRC information (e.g. [OK] or [NO])
    
    Returns a list of bytes.
    """

    # Read in entire file contents
    _f = open(filename, 'r')
    _data = _f.read()
    _f.close()


    # Sondehub either provides a list of json objects, or one json object per line.
    frames = []
    if _data[0] == '[':
        # List. Just load this in.
        logging.debug("Got list of objects.")
        frames = json.loads(_data)
    elif _data[0] == '{':
        logging.debug("Got JSONL file.")
        for line in _data:
            frames.append(json.loads(line))
    else:
        return []

    logging.debug(f"Got {len(frames)} JSON frames.")

    output = []
    for _frame in frames:
        if 'raw' in _frame:
            _bytes = base64.b64decode(_frame['raw'])
            output.append(_bytes)

    return output


if __name__ == "__main__":
    import argparse
    import pprint
    import sys
    from ..RS41.decoder import decode as rs41_decode
    from ..RS41.decoder import to_autorx_log as rs41_log
    from ..RS41 import RS41
    from ..LMS6_403.decoder import decode as lms6_403_decode
    from ..LMS6_403.decoder import to_autorx_log as lms6_403_log
    from ..LMS6_403 import LMS6_403

    # Command line arguments.
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "filename", help="Filename to Open",
    )
    parser.add_argument(
        "-t", "--type", help="Radiosonde type (RS41, LMS6_403, DFM, etc...)", default="RS41"
    )
    parser.add_argument(
        "-v", "--verbose", help="Enable debug output.", action="store_true"
    )
    parser.add_argument(
        "-c", "--csv", help="Output as CSV", action="store_true", default=False
    )
    parser.add_argument(
        "--hex", help="Dump frames back to file as lines of hex", default=None
    )
    args = parser.parse_args()

    if args.verbose:
        _log_level = logging.DEBUG
    else:
        _log_level = logging.INFO

    # Setup Logging
    logging.basicConfig(
        format="%(asctime)s %(levelname)s: %(message)s", level=_log_level
    )

    
    if args.type == "RS41":
        decode_func = rs41_decode
        log_func = rs41_log
    # Other types here
    elif args.type == "LMS6_403":
        log_func = lms6_403_log
        decode_func = lms6_403_decode
    else:
        logging.critical("Unknown Radiosonde Type!")
        sys.exit(1)

    # Read file
    frames = read_sondehub_json(args.filename)

    # Dump frames back out to lines of hex if requested
    if args.hex:
        _f = open(args.hex,'w')
        for _frame in frames:
            _f.write(codecs.encode(_frame, 'hex').decode().upper()+"\n")
        _f.close()
    
    #print(frames)
    #pprint.pprint(decode(_hex))

    _rs41 = RS41()

    _lms6_403 = LMS6_403()

    for _raw_frame in frames:
        try:
            if args.type == "RS41":
                _frame = _rs41.add_frame(_raw_frame)
                #_frame = decode_func(_raw_frame)
            elif args.type == "LMS6_403":
                #_frame = _raw_frame
                _frame = _lms6_403.add_frame(_raw_frame)
                #_frame = decode_func(_raw_frame)

            if args.csv:
                print(log_func(_frame))
            else:
                pprint.pprint(_frame)

        except Exception as e:
            logging.exception("Issue parsing frame", exc_info=e)
            continue

