"""How big a commit would be: sizes by folder of all files git neither has nor ignores, and the biggest ones. Usage: python repo_sizes.py"""
import collections
import os
import subprocess

root = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=10).stdout.strip()
names = subprocess.run(["git", "ls-files", "-o", "-m", "--exclude-standard", "-z"], cwd=root, capture_output=True, timeout=60).stdout.decode("utf-8").split("\0")
sizes = {n: os.path.getsize(os.path.join(root, n)) for n in set(names) if n and os.path.exists(os.path.join(root, n))}
folders = collections.Counter()
count = collections.Counter()
for name, size in sizes.items():
    key = "/".join(name.split("/")[:3])
    folders[key] += size
    count[key] += 1
print(f"{len(sizes)} files, {sum(sizes.values()) / 1e6:.0f} MB")
for key, size in folders.most_common(45):
    print(f"{size / 1e6:8.1f} MB {count[key]:5d}  {key}")
print("over 45 MB:")
for name, size in sorted(sizes.items(), key=lambda x: -x[1]):
    if size > 45e6:
        print(f"{size / 1e6:8.1f} MB  {name}")
