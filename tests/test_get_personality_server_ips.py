import sys
from pathlib import Path


def main():
    personality_file_path = Path(r"C:\Users\bknox\OneDrive - MICROLISE LIMITED\001 - MAIN - OneDrive\009 - MISC\Multi Stager firmware\SG14 Firmware\SG14-DVR-test.txt")

    if not personality_file_path.is_file():
        print(f"Personality file not found: {personality_file_path}")
        return

    src_path = Path(__file__).resolve().parents[1] / "src"
    sys.path.insert(0, str(src_path))
    from gui.display_devices import get_personality_server_ips

    server_ips = get_personality_server_ips(personality_file_path)
    if server_ips:
        for server_ip in server_ips:
            print(f"Found IP:{server_ip}:")
    else:
        print("No valid HostIP or DVRHostIP address found.")


if __name__ == "__main__":
    main()
