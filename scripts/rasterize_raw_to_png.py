from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from tqdm import tqdm


def _rel_out_dir(raw_root: Path, src: Path) -> Path:
    rel = src.relative_to(raw_root)
    return rel.parent


def rasterize_pdf(
    pdf_path: Path, raw_root: Path, images_root: Path, dpi: int, resume: bool
) -> int:
    import fitz  # PyMuPDF

    rel_parent = _rel_out_dir(raw_root, pdf_path)
    out_dir = images_root / rel_parent
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(str(pdf_path))
    n_written = 0
    try:
        for page_index in range(doc.page_count):
            out_path = out_dir / f"{pdf_path.stem}__p{page_index:04d}.png"
            if resume and out_path.exists():
                continue
            page = doc.load_page(page_index)
            pix = page.get_pixmap(dpi=dpi)
            pix.save(str(out_path))
            n_written += 1
    finally:
        doc.close()
    return n_written


def _oda_convert_dwg_to_dxf(dwg_path: Path, dxf_dir: Path) -> Path:
    oda = shutil.which("ODAFileConverter")
    if not oda:
        raise RuntimeError(
            "ODAFileConverter not found. Install odafileconverter (e.g. apt install odafileconverter) "
            "to rasterize .dwg files."
        )
    with tempfile.TemporaryDirectory(prefix="oda_dwg_") as td:
        tdp = Path(td)
        tin = tdp / "in"
        tout = tdp / "out"
        tin.mkdir()
        tout.mkdir()
        shutil.copy2(dwg_path, tin / dwg_path.name)
        proc = subprocess.run(
            [oda, str(tin), str(tout), "ACAD2018", "DXF", "0", "1"],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"ODAFileConverter failed (code {proc.returncode}): "
                f"{proc.stderr or proc.stdout or 'no output'}"
            )
        dxfs = list(tout.glob("*.dxf")) + list(tout.glob("*.DXF"))
        if not dxfs:
            raise RuntimeError("ODAFileConverter produced no DXF")
        dxf_path = dxfs[0]
        dxf_dir.mkdir(parents=True, exist_ok=True)
        dest = dxf_dir / (dwg_path.stem + ".dxf")
        shutil.copy2(dxf_path, dest)
        return dest


def rasterize_dxf_to_png(dxf_path: Path, png_path: Path, dpi: int) -> None:
    import ezdxf
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.frontend import Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.addons.drawing.properties import LayoutProperties, RenderContext

    doc = ezdxf.readfile(str(dxf_path))
    msp = doc.modelspace()
    png_path.parent.mkdir(parents=True, exist_ok=True)
    config = Configuration(
        background_policy=BackgroundPolicy.WHITE,
        color_policy=ColorPolicy.COLOR,
    )
    fig = plt.figure(dpi=dpi)
    ax = fig.add_axes((0, 0, 1, 1))
    ctx = RenderContext(doc, export_mode=True)
    layout_properties = LayoutProperties.from_layout(msp)
    backend = MatplotlibBackend(ax)
    Frontend(ctx, backend, config).draw_layout(
        msp,
        finalize=True,
        layout_properties=layout_properties,
    )
    fig.savefig(
        str(png_path),
        dpi=dpi,
        facecolor=ax.get_facecolor(),
        transparent=True,
    )
    plt.close(fig)


def rasterize_dwg(
    dwg_path: Path,
    raw_root: Path,
    images_root: Path,
    dpi: int,
    resume: bool,
    keep_intermediate_dxf: Path | None,
) -> bool:
    rel_parent = _rel_out_dir(raw_root, dwg_path)
    out_dir = images_root / rel_parent
    png_path = out_dir / f"{dwg_path.stem}.png"
    if resume and png_path.exists():
        return True

    if keep_intermediate_dxf is not None:
        keep_intermediate_dxf.mkdir(parents=True, exist_ok=True)
        dxf_path = _oda_convert_dwg_to_dxf(dwg_path, keep_intermediate_dxf)
    else:
        with tempfile.TemporaryDirectory(prefix="oda_dxf_") as td:
            dxf_path = _oda_convert_dwg_to_dxf(dwg_path, Path(td))
            rasterize_dxf_to_png(dxf_path, png_path, dpi)
        return True

    rasterize_dxf_to_png(dxf_path, png_path, dpi)
    return True


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert all PDF and DWG under raw/ to PNGs under raw_images/ (mirrored paths).",
    )
    parser.add_argument("--raw-dir", type=Path, default=Path("raw"))
    parser.add_argument("--out-dir", type=Path, default=Path("raw_images"))
    parser.add_argument("--dpi", type=int, default=250)
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Re-render even when output PNGs already exist.",
    )
    parser.add_argument(
        "--keep-dxf-dir",
        type=Path,
        default=None,
        help="If set, keep ODA-produced DXF files in this folder (for debugging).",
    )
    parser.add_argument(
        "--formats",
        default="pdf,dwg",
        help="Comma-separated list: pdf, dwg (default: both).",
    )
    args = parser.parse_args()
    raw_dir = args.raw_dir.resolve()
    out_dir = args.out_dir.resolve()
    resume = not args.no_resume

    if not raw_dir.is_dir():
        raise SystemExit(f"--raw-dir is not a directory: {raw_dir}")

    pdfs = sorted(raw_dir.rglob("*.pdf")) + sorted(raw_dir.rglob("*.PDF"))
    dwgs = sorted(raw_dir.rglob("*.dwg")) + sorted(raw_dir.rglob("*.DWG"))
    pdfs = list(dict.fromkeys(pdfs))
    dwgs = list(dict.fromkeys(dwgs))

    out_dir.mkdir(parents=True, exist_ok=True)

    formats = {x.strip().lower() for x in args.formats.split(",") if x.strip()}
    unknown = formats - {"pdf", "dwg"}
    if unknown:
        raise SystemExit(f"unknown --formats entries: {unknown}")

    pdf_written = 0
    if "pdf" in formats:
        for p in tqdm(pdfs, desc="PDF"):
            try:
                pdf_written += rasterize_pdf(p, raw_dir, out_dir, args.dpi, resume)
            except Exception as e:
                warnings.warn(f"PDF failed {p}: {e}", stacklevel=1)

    dwg_ok = 0
    if "dwg" in formats:
        for p in tqdm(dwgs, desc="DWG"):
            try:
                rasterize_dwg(p, raw_dir, out_dir, args.dpi, resume, args.keep_dxf_dir)
                dwg_ok += 1
            except Exception as e:
                warnings.warn(f"DWG failed {p}: {e}", stacklevel=1)

    pdf_note = str(pdf_written) if "pdf" in formats else "skipped"
    dwg_note = f"{dwg_ok}/{len(dwgs)}" if "dwg" in formats else "skipped"
    print(
        f"Done. formats={sorted(formats)} PDF pages written: {pdf_note}, "
        f"DWG ok: {dwg_note}, outputs under {out_dir}"
    )


if __name__ == "__main__":
    main()
