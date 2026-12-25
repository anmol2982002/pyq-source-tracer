"""Tests must never reach the live site's backup, even though .env holds its address and token."""
import os

for _key in ("HF_DATASET_REPO", "HF_TOKEN", "CLOUD_SYNC_URL"):
    os.environ[_key] = ""  # a variable that is already set is not read from .env
