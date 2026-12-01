"""
Start the Morgan kiosk prototype.

    python3 run.py              -> http://127.0.0.1:8000
    python3 run.py --reset      -> delete the database and reload the sample data
    python3 run.py --host 0.0.0.0   -> let tablets/other computers on the network connect
"""

import argparse

from museum.server import create_server


def main():
    parser = argparse.ArgumentParser(description="Morgan Library & Museum visitor kiosk prototype")
    parser.add_argument("--host", default="127.0.0.1", help="address to listen on (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="port to listen on (default 8000)")
    parser.add_argument("--reset", action="store_true", help="delete the database and load the sample data again")
    args = parser.parse_args()

    server, _ = create_server(host=args.host, port=args.port, reset=args.reset)
    shown_host = "127.0.0.1" if args.host == "0.0.0.0" else args.host
    print("Morgan kiosk prototype is running.")
    print("  Visitor kiosk : http://%s:%d/?kiosk=KIOSK_1" % (shown_host, args.port))
    print("  Staff screen  : http://%s:%d/staff" % (shown_host, args.port))
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
