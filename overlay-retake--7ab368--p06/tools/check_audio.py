"""Decode every accepted clip from the real output EPUB, using ffmpeg."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from array import array
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from book import Book, clock

def main(path):
    book = Book(path, True)
    with TemporaryDirectory() as tmp:
        for segments in book.chapters.values():
            for segment in segments:
                clip, = segment.clips
                audio = Path(tmp)/Path(clip["audio"]).name
                audio.write_bytes(book.files[clip["audio"]])
                length = clock(clip["end"])-clock(clip["begin"])
                pcm = subprocess.check_output(["ffmpeg","-v","error","-i",str(audio),"-ss",str(clock(clip["begin"])),
                                              "-t",str(length),"-ar","16000","-ac","1","-f","s16le","-"])
                samples = array("h",pcm)
                assert abs(len(samples)-float(length)*16000) <= 1 and any(samples), segment.key
                print(segment.key, len(samples), "non-silent decoded samples")

if __name__ == "__main__":
    main(sys.argv[1])
