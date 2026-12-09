"""Compatibility entry point; the active release validator is validate_adc.py."""
from validate_adc import main
if __name__=='__main__':
    raise SystemExit(main())
