# Bug reports from the ops team

We use this TOML library (the `tomlkit` package in this folder) inside our internal deployment tool. Since we upgraded to this version, four things broke. We only know the symptoms; nobody on the team has looked inside the library.

## 1. Some sites run their scheduled jobs at the wrong time

Each site has a `site.toml` with lines like `next_run = 2026-03-02T06:00:00+01:00`. Paris (+01:00), New York (-05:00) and UTC sites are fine. Our Mumbai (+05:30), Kathmandu (+05:45) and St. John's (-03:30) sites now run their jobs at the wrong time.

## 2. Some firmware files no longer load

About one firmware file in ten now fails to load with an "Invalid value" error. Python's built-in `tomllib` reads all of them fine. Here is one that fails:

```toml
[board]
name = "edge-7"
revision = 3
clock_hz = 48_000_000
flash_base = 0x0800_0000
ram_size = 0x2_0000
debug_mask = 0xDEAD_BEEF
pins = [0b1010_1010, 0o755, 1_024]
```

## 3. Paths written by the tool come back corrupted

The tool writes Windows network paths into the config, for example `doc["deploy"]["share"] = r"\\fileserver\builds\nightly"`, then saves the file. When the file is read back (by this library or by `tomllib`), the value is not the same path any more: it contains an invisible control character and the beginning of the path is wrong. Local paths like `C:\builds` seem fine.

## 4. Removing a host removes the wrong one in the saved file

The cluster config has a multi-line `hosts` array with comment lines in it. When the tool does `del doc["cluster"]["hosts"][i]`, the Python list looks right, but in the saved file the host we removed is still there and another host is gone. Arrays without comments behave correctly.

---

Fix the root cause of each problem in the library source code.
