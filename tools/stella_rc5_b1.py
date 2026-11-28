"""RC5-aware wrapper around the preserved RC4 smoke driver."""
from pathlib import Path
s=Path("tests/stella_libretro.py").read_text()
old="all(k<=6 for k in s[\"kind\"])"
assert s.count(old)==1
s=s.replace(old,"all(k<=8 for k in s[\"kind\"])")
# Existing agent can ignore optional objects; mandatory invariant remains.
exec(compile(s,"tests/stella_libretro.py+RC5-B1","exec"))
