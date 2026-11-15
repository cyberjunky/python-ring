# python-ring

Python library for Ring doorbells, cameras, chimes and intercoms.

It's a maintained continuation of
[python-ring-doorbell](https://github.com/python-ring-doorbell/python-ring-doorbell),
which hasn't had a release since February 2026. It adds the newer Ring devices,
fixes for the event listener and WebRTC streams, and a few new features. See
[CHANGELOG.md](CHANGELOG.md).

## Install

```
pip install python-ring
```

The import name is `python_ring`:

```python
import asyncio
import getpass

from python_ring import Auth, Requires2FAError, Ring


async def main() -> None:
    auth = Auth("MyProject/1.0")
    username = input("Username: ")
    password = getpass.getpass("Password: ")
    try:
        await auth.async_fetch_token(username, password)
    except Requires2FAError:
        await auth.async_fetch_token(username, password, input("2FA code: "))

    ring = Ring(auth)
    await ring.async_update_data()
    for device in ring.devices().all_devices:
        print(device.name, device.model)
    await auth.async_close()


asyncio.run(main())
```

There's also a command line tool, `python-ring`. Run `python-ring --help` to
see what it can do.

## Home Assistant

A custom Ring integration that uses this library is available at
[cyberjunky/home-assistant-ring](https://github.com/cyberjunky/home-assistant-ring).

## Development

```
uv sync
uv run pytest
```

On Windows, add `--force-enable-socket` to the pytest command. The asyncio
event loop there needs a local socket.

## License and credits

LGPL-3.0-or-later, see [LICENSE](LICENSE).

This project is derived from python-ring-doorbell, copyright the
python-ring-doorbell developers, and is distributed under the same license. The
changes made since version 0.9.14 are listed in [CHANGELOG.md](CHANGELOG.md).
