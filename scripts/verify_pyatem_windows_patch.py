from pathlib import Path
import sys


EXPECTED_DEFINITIONS = (
    "#define bt709_coeff_r 0.2126",
    "#define bt709_coeff_g 0.7152",
    "#define bt709_coeff_b 0.0722",
    "#define bt709_coeff_ri (1.0 - bt709_coeff_r)",
    "#define bt709_coeff_bi (1.0 - bt709_coeff_b)",
    "#define bt709_coeff_bg (bt709_coeff_b / bt709_coeff_g)",
    "#define bt709_coeff_rg (bt709_coeff_r / bt709_coeff_g)",
    "#define y_offset (16 << 8)",
    "#define y_range 219",
    "#define cr_offset (128 << 8)",
    "#define cr_range 224",
    "#define cr_middle (224 / 2)",
    "#define bt709_ri_range (bt709_coeff_ri / cr_middle)",
    "#define bt709_bi_range (bt709_coeff_bi / cr_middle)",
)

OLD_DEFINITIONS = (
    "const double bt709_coeff_r =",
    "const double bt709_coeff_g =",
    "const double bt709_coeff_b =",
    "const double bt709_coeff_ri =",
    "const double bt709_coeff_bi =",
    "const double bt709_coeff_bg =",
    "const double bt709_coeff_rg =",
    "const int y_offset =",
    "const int y_range =",
    "const int cr_offset =",
    "const int cr_range =",
    "const int cr_middle =",
    "const double bt709_ri_range =",
    "const double bt709_bi_range =",
)


def main() -> int:
    if len(sys.argv) != 2:
        print(
            "Usage: verify_pyatem_windows_patch.py <pyatem-source-directory>",
            file=sys.stderr,
        )
        return 2

    source_path = Path(sys.argv[1]) / "pyatem" / "mediaconvertmodule.c"
    if not source_path.is_file():
        print(f"ERROR: Patched source file not found: {source_path}", file=sys.stderr)
        return 1

    lines = source_path.read_text(encoding="utf-8").splitlines()
    print(f"--- {source_path}: lines 1-32 ---")
    for line_number, line in enumerate(lines[:32], start=1):
        print(f"{line_number:4}: {line}")

    missing = [line for line in EXPECTED_DEFINITIONS if line not in lines]
    stale = [line for line in OLD_DEFINITIONS if any(item.startswith(line) for item in lines)]
    if missing or stale:
        print("ERROR: pyatem 0.10.0 source does not contain the expected MSVC patch.", file=sys.stderr)
        if missing:
            print("Missing expected definitions:", file=sys.stderr)
            for line in missing:
                print(f"  {line}", file=sys.stderr)
        if stale:
            print("Unpatched definitions still present:", file=sys.stderr)
            for line in stale:
                print(f"  {line}", file=sys.stderr)
        return 1

    print("Verified: all patched definitions are present and the MSVC-incompatible definitions are absent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
