#!/usr/bin/env python3
"""
PDF Compressor Script - Aggressive compression for 50%+ size reduction.

Installation (Ubuntu/Debian - RECOMMENDED):
  sudo apt-get update
  sudo apt-get install ghostscript

Or with pip:
  pip install --user pikepdf
"""

import os
import sys
import argparse
import subprocess
from pathlib import Path

def check_tools():
    """Check what compression tools are available."""
    available = []

    # Ghostscript (best - can achieve 50-80% reduction)
    try:
        result = subprocess.run(["gs", "--version"], capture_output=True, text=True)
        if result.returncode == 0:
            available.append("ghostscript")
            print(f"✓ Ghostscript {result.stdout.strip()} (BEST)")
    except FileNotFoundError:
        pass

    # pikepdf (moderate - 10-30% reduction)
    try:
        import pikepdf
        available.append("pikepdf")
        print("✓ pikepdf (moderate)")
    except ImportError:
        pass

    # PyPDF2 (minimal - 5-10% reduction)
    try:
        import PyPDF2
        available.append("PyPDF2")
        print("⚠ PyPDF2 (limited)")
    except ImportError:
        pass

    if not available:
        print("✗ No compression tools found!")
        print("\nInstall one of:")
        print("  sudo apt-get install ghostscript")
        print("  # or")
        print("  pip install --user pikepdf")
        return None

    return available

def compress_with_ghostscript(input_path, output_path, target_reduction=0.5):
    """Compress using Ghostscript - achieves 50-80% reduction on image-heavy PDFs."""
    print("\n→ Using Ghostscript (aggressive)...")

    # Choose quality setting based on target
    if target_reduction >= 0.6:
        settings = "/screen"  # Low quality, very small (150 DPI)
        print("   Quality: Low (screen) - max compression")
    elif target_reduction >= 0.4:
        settings = "/ebook"  # Medium quality (300 DPI)
        print("   Quality: Medium (ebook) - balanced")
    else:
        settings = "/printer"  # Higher quality (600 DPI)
        print("   Quality: High (printer) - less compression")

    cmd = [
        "gs", "-sDEVICE=pdfwrite",
        "-dCompatibilityLevel=1.4",
        f"-dPDFSETTINGS={settings}",
        "-dNOPAUSE", "-dQUIET", "-dBATCH",
        "-dDetectDuplicateImages=true",
        "-dCompressFonts=true",
        "-dEmbedAllFonts=false",
        "-dSubsetFonts=true",
        "-dOptimize=true",
        "-dColorImageDownsampleType=/Bicubic",
        "-dGrayImageDownsampleType=/Bicubic",
        "-dMonoImageDownsampleType=/Subsample",
        "-dColorImageResolution=150",  # Downsample color images
        "-dGrayImageResolution=150",   # Downsample grayscale
        f"-sOutputFile={output_path}",
        str(input_path)
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"   Error: {result.stderr}")
        raise RuntimeError("Ghostscript failed")

    if output_path.exists():
        return output_path
    else:
        raise RuntimeError("No output file created")

def compress_with_pikepdf(input_path, output_path):
    """Compress using pikepdf - moderate compression."""
    print("\n→ Using pikepdf (moderate)...")
    import pikepdf

    pdf = pikepdf.open(input_path)
    pdf.save(
        output_path,
        compress_streams=True,
        object_stream_mode=pikepdf.ObjectStreamMode.generate,
        linearize=True
    )
    pdf.close()

def compress_with_pypdf2(input_path, output_path):
    """Fallback compression - minimal."""
    print("\n→ Using PyPDF2 (minimal)...")
    import PyPDF2

    reader = PyPDF2.PdfReader(input_path)
    writer = PyPDF2.PdfWriter()

    for page in reader.pages:
        writer.add_page(page)

    with open(output_path, 'wb') as f:
        writer.write(f)

def main():
    parser = argparse.ArgumentParser(
        description="Aggressively compress PDFs to 50%+ of original size",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s sakshi_portfolio_26.pdf                    # Default 50%% reduction
  %(prog)s input.pdf -o output.pdf --reduction 60     # Target 60%% reduction
  %(prog)s file.pdf --reduction 70                     # Target 70%% reduction

TIP: Install Ghostscript for best results:
  sudo apt-get install ghostscript
        """
    )

    parser.add_argument("input", help="Input PDF file")
    parser.add_argument("-o", "--output", help="Output PDF file (default: input_compressed.pdf)")
    parser.add_argument(
        "-r", "--reduction",
        type=float,
        default=50,
        help="Target reduction percentage (e.g., 50 for 50%%)"
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: File not found: {input_path}")
        sys.exit(1)

    # Set output path
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = input_path.parent / f"{input_path.stem}_compressed{input_path.suffix}"

    # Check available tools
    tools = check_tools()
    if not tools:
        sys.exit(1)

    # Target reduction as decimal
    target_reduction = args.reduction / 100.0

    # Try compression methods in order
    original_size = input_path.stat().st_size

    if "ghostscript" in tools:
        try:
            compress_with_ghostscript(input_path, output_path, target_reduction)
        except Exception as e:
            print(f"   Ghostscript failed: {e}")
            if "pikepdf" in tools:
                print("   Falling back to pikepdf...")
                compress_with_pikepdf(input_path, output_path)
            elif "PyPDF2" in tools:
                print("   Falling back to PyPDF2...")
                compress_with_pypdf2(input_path, output_path)
            else:
                print("   No fallback available!")
                sys.exit(1)
    elif "pikepdf" in tools:
        compress_with_pikepdf(input_path, output_path)
    elif "PyPDF2" in tools:
        compress_with_pypdf2(input_path, output_path)
    else:
        print("No compression method available!")
        sys.exit(1)

    # Report results
    if output_path.exists():
        compressed_size = output_path.stat().st_size
        actual_reduction = ((original_size - compressed_size) / original_size) * 100

        print(f"\n{'='*60}")
        print(f"✓ Compression complete!")
        print(f"  Original:  {original_size / 1024 / 1024:6.2f} MB")
        print(f"  Compressed: {compressed_size / 1024 / 1024:6.2f} MB")
        print(f"  Reduction:  {actual_reduction:5.1f}%")
        print(f"  Output:     {output_path}")
        print(f"{'='*60}\n")

        # Check GitHub limits
        if compressed_size > 100 * 1024 * 1024:
            print("⚠ WARNING: File exceeds GitHub's 100MB hard limit!")
            print("   Options: Use Git LFS, split the PDF, or use Ghostscript with higher quality")
        elif compressed_size > 50 * 1024 * 1024:
            print("⚠ Note: File exceeds GitHub's 50MB recommended limit.")
            print("   Consider: git lfs install && git lfs track '*.pdf'")
        else:
            print("✓ File is within GitHub's recommended limit (50MB)")

        # Advice based on results
        if actual_reduction < args.reduction * 0.7:
            print("\n💡 TIP: For better compression, install Ghostscript:")
            print("   sudo apt-get install ghostscript")

if __name__ == "__main__":
    main()
