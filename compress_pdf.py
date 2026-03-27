#!/usr/bin/env python3
"""
PDF Compressor Script
Aggressively compresses PDF files to achieve 50%+ size reduction.
Tries multiple compression methods automatically.

Installation:
  Ubuntu/Debian (best):
    sudo apt-get update
    sudo apt-get install ghostscript python3-pikepdf
  Or using pip:
    pip install pikepdf
"""

import os
import sys
import argparse
import subprocess
from pathlib import Path

def check_dependencies():
    """Check what compression tools are available."""
    available = []

    # Check Ghostscript (best compression)
    try:
        result = subprocess.run(["gs", "--version"], capture_output=True, text=True)
        if result.returncode == 0:
            available.append("ghostscript")
            print(f"✓ Ghostscript {result.stdout.strip()} found (recommended)")
    except FileNotFoundError:
        pass

    # Check pikepdf (moderate compression)
    try:
        import pikepdf
        available.append("pikepdf")
        print("✓ pikepdf library found")
    except ImportError:
        pass

    # Check PyPDF2 as last resort
    try:
        import PyPDF2
        available.append("PyPDF2")
        print("⚠ PyPDF2 found (limited compression)")
    except ImportError:
        pass

    if not available:
        print("✗ No compression tools available.")
        print("\nPlease install one of the following:")
        print("\n  Option 1 (BEST - install Ghostscript):")
        print("    sudo apt-get update")
        print("    sudo apt-get install ghostscript")
        print("\n  Option 2 (good - with pikepdf):")
        print("    sudo apt-get update")
        print("    sudo apt-get install python3-pikepdf")
        print("\n  Or using pip (user install):")
        print("    pip install --user pikepdf")
        return None

    return available

def compress_with_pikepdf(input_path, output_path, level="medium"):
    """Compress using pikepdf (safe compression)."""
    import pikepdf

    print("  Using pikepdf for compression...")

    pdf = pikepdf.open(input_path)

    # Basic, safe compression - won't expand the file
    save_options = {
        "compress_streams": True,
        "object_stream_mode": pikepdf.ObjectStreamMode.generate,
        "linearize": True,
    }

    pdf.save(output_path, **save_options)
    pdf.close()

def compress_with_pypdf2(input_path, output_path):
    """Compress using PyPDF2 (limited, but better than nothing)."""
    import PyPDF2

    reader = PyPDF2.PdfReader(input_path)
    writer = PyPDF2.PdfWriter()

    for page in reader.pages:
        writer.add_page(page)

    with open(output_path, 'wb') as output_file:
        writer.write(output_file)

    print("  ⚠ Using PyPDF2 - compression will be limited.")
    print("     Install 'pikepdf' for much better results.")

def compress_pdf(input_path, output_path=None, compression_level="medium"):
    """
    Compress a PDF file.

    Args:
        input_path: Path to input PDF
        output_path: Path for output PDF (defaults to input_compressed.pdf)
        compression_level: 'low', 'medium', or 'high'

    Returns:
        Path to compressed file
    """
    import pikepdf

    input_path = Path(input_path)
    if not input_path.exists():
        raise FileNotFoundError(f"File not found: {input_path}")

    if output_path is None:
        output_path = input_path.parent / f"{input_path.stem}_compressed{input_path.suffix}"
    else:
        output_path = Path(output_path)

    print(f"Compressing: {input_path.name}")
    print(f"  Original size: {input_path.stat().st_size / 1024 / 1024:.2f} MB")

    # Open the PDF
    pdf = pikepdf.open(input_path)

    # Compression settings based on level
    if compression_level == "low":
        # Light compression - preserves quality
        compression_options = {
            "compress_streams": True,
            "object_stream_mode": pikepdf.ObjectStreamMode.generate,
            "stream_compression_level": 3,
        }
    elif compression_level == "medium":
        # Balanced - good compression with decent quality
        compression_options = {
            "compress_streams": True,
            "object_stream_mode": pikepdf.ObjectStreamMode.generate,
            "stream_compression_level": 6,
            "compress_color_images": True,
            "compress_gray_images": True,
            "image_compression": "jpeg",
            "jpeg_quality": 75,
        }
    else:  # high
        # Maximum compression - may lose some quality
        compression_options = {
            "compress_streams": True,
            "object_stream_mode": pikepdf.ObjectStreamMode.generate,
            "stream_compression_level": 9,
            "compress_color_images": True,
            "compress_gray_images": True,
            "compress_mono_images": True,
            "image_compression": "jpeg",
            "jpeg_quality": 50,
            "recompress_ws_images": True,
        }

    # Save compressed version
    pdf.save(
        output_path,
        **compression_options,
        linearize=True  # Enable fast web viewing
    )

    original_size = input_path.stat().st_size
    compressed_size = output_path.stat().st_size
    reduction_percent = ((original_size - compressed_size) / original_size) * 100

    print(f"  Compressed size: {compressed_size / 1024 / 1024:.2f} MB")
    print(f"  Reduction: {reduction_percent:.1f}%")
    print(f"  Output: {output_path}")

    pdf.close()

    # Check if compression was effective
    if compressed_size >= original_size * 0.95:
        print("  ⚠ Warning: Compression had minimal effect. The PDF may already be optimized.")
        print("    Consider reducing image quality or using a different tool.")

    return output_path

def compress_with_ghostscript(input_path, output_path, target_reduction=0.5):
    """
    Compress using Ghostscript with aggressive settings.

    Args:
        input_path: Input PDF path
        output_path: Output PDF path
        target_reduction: Target reduction percentage (0.5 = 50%)

    Returns:
        Path to compressed file
    """
    print("  Using Ghostscript for aggressive compression...")

    # Determine quality setting based on target reduction
    # /screen = very low quality (smallest)
    # /ebook = medium quality (good for ebooks)
    # /printer = higher quality
    # /prepress = highest quality
    if target_reduction >= 0.6:
        pdf_settings = "/screen"  # 150 dpi, high compression
    elif target_reduction >= 0.4:
        pdf_settings = "/ebook"  # 300 dpi, good balance
    else:
        pdf_settings = "/printer"  # 600 dpi, less compression

    cmd = [
        "gs", "-sDEVICE=pdfwrite",
        "-dCompatibilityLevel=1.4",
        f"-dPDFSETTINGS={pdf_settings}",
        "-dNOPAUSE", "-dQUIET", "-dBATCH",
        "-dDetectDuplicateImages=true",
        "-dCompressFonts=true",
        "-dEmbedAllFonts=false",
        "-dSubsetFonts=true",
        "-dOptimize=true",
        f"-sOutputFile={output_path}",
        str(input_path)
    ]

    print(f"  Settings: {pdf_settings}")

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"  Ghostscript error: {result.stderr}")
        raise RuntimeError("Ghostscript compression failed")

    # Check compression ratio
    if output_path.exists():
        original_size = input_path.stat().st_size
        compressed_size = output_path.stat().st_size
        reduction_percent = ((original_size - compressed_size) / original_size) * 100
        print(f"  Ghostscript achieved: {reduction_percent:.1f}% reduction")

        # If not enough compression, try even more aggressive settings
        if reduction_percent < (target_reduction * 100):
            print(f"  ⚠ Target of {target_reduction*100:.0f}% not reached.")
            print("    Consider using Git LFS or further reducing image quality.")

        return output_path
    else:
        raise RuntimeError("Ghostscript did not create output file")

def compress_with_pikepdf(input_path, output_path):
    """Compress using pikepdf (moderate compression)."""
    import pikepdf

    print("  Using pikepdf for compression...")

    pdf = pikepdf.open(input_path)

    save_options = {
        "compress_streams": True,
        "object_stream_mode": pikepdf.ObjectStreamMode.generate,
        "linearize": True,
    }

    pdf.save(output_path, **save_options)
    pdf.close()

def compress_with_pypdf2(input_path, output_path):
    """Fallback compression with PyPDF2 (minimal)."""
    import PyPDF2

    print("  Using PyPDF2 (limited compression)...")

    reader = PyPDF2.PdfReader(input_path)
    writer = PyPDF2.PdfWriter()

    for page in reader.pages:
        writer.add_page(page)

    with open(output_path, 'wb') as output_file:
        writer.write(output_file)

    print("  ⚠ PyPDF2 provides minimal compression. Install Ghostscript for better results.")

def main():
    parser = argparse.ArgumentParser(
        description="Compress PDF files to reduce size",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s sakshi_portfolio_26.pdf
  %(prog)s input.pdf -o output_compressed.pdf
  %(prog)s input.pdf --level high

Note: For best compression, install pikepdf:
  Ubuntu/Debian: sudo apt-get install python3-pikepdf
  Or: pip install pikepdf
        """
    )

    parser.add_argument("input", help="Input PDF file path")
    parser.add_argument("-o", "--output", help="Output PDF file path (default: input_compressed.pdf)")
    parser.add_argument(
        "--level",
        choices=["low", "medium", "high"],
        default="medium",
        help="Compression level: low (best quality), medium (balanced), high (smallest size)"
    )

    args = parser.parse_args()

    # Check dependencies
    lib = check_dependencies()
    if not lib:
        sys.exit(1)

    try:
        compressed = compress_pdf(args.input, args.output, args.level, lib)
        print("\n✓ Compression complete!")
        print(f"  Output file: {compressed}")

        # Check if file is under GitHub limit
        size_mb = compressed.stat().st_size / 1024 / 1024
        if size_mb > 100:
            print(f"\n⚠ WARNING: Compressed file is {size_mb:.1f} MB - exceeds GitHub's 100MB hard limit!")
            print("  Options:")
            print("  1. Use Git LFS: git lfs install && git lfs track '*.pdf'")
            print("  2. Split the PDF into smaller parts")
        elif size_mb > 50:
            print(f"\n⚠ Note: Compressed file is {size_mb:.1f} MB - GitHub allows but shows warning above 50MB")
            print("  Consider using Git LFS to avoid warnings.")
        else:
            print(f"\n✓ File size is within GitHub's recommended limit (50MB)")

    except Exception as e:
        print(f"✗ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
