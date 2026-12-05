"""Local, metadata-free photo pair preparation (no registration or inference)."""
import argparse
from pathlib import Path
from PIL import Image, ImageOps


def prepare_pair(source, marble, output_dir, size=1024):
    if not 1 <= size <= 4096:
        raise ValueError('size must be between 1 and 4096')
    inputs = [Path(source), Path(marble)]
    out = Path(output_dir)
    targets = [out / 'source.png', out / 'marble.png']
    if any(t.resolve() == p.resolve() for t in targets for p in inputs):
        raise ValueError('output would overwrite input')
    canvases = []
    for path in inputs:
        with Image.open(path) as original:
            photo = ImageOps.exif_transpose(original).convert('RGBA')
            photo = ImageOps.contain(photo, (size, size), Image.Resampling.LANCZOS)
            canvas = Image.new('RGB', (size, size), 'white')
            canvas.paste(photo, ((size-photo.width)//2, (size-photo.height)//2), photo)
            canvases.append(canvas)
    out.mkdir(parents=True, exist_ok=True)
    created = []
    try:
        for canvas, target in zip(canvases, targets):
            with target.open('xb') as stream:
                created.append(target)
                canvas.save(stream, format='PNG')
    except BaseException:
        for target in created:
            target.unlink()
        raise
    return tuple(targets)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('marble')
    parser.add_argument('output_dir')
    parser.add_argument('--size', type=int, default=1024)
    args = parser.parse_args()
    for path in prepare_pair(args.source, args.marble, args.output_dir, args.size):
        print(path)


if __name__ == '__main__':
    main()
