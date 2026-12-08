"""支持 ``python -m wacai_export`` 直接运行。"""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
