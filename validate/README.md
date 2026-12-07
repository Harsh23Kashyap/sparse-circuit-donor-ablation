# validate

- `validate_extension.py`: independent recomputation of the extension results from raw outputs; imports nothing from src/ or scripts/. Plants 5 corruptions and checks each is rejected.
- `rerun_extension.py`: clean rerun of all 10 calls in fresh caches, compared within the PROTOCOL.md tolerance.
