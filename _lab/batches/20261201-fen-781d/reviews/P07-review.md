# P07 WebVTT thumbnail audit — independent V1 review

Reviewer `/root/p13`, author `/root/p07`, frozen tree `5445ea7fd38eb2a4009f4e15f77d077733c3d7bb`. Exercised the CLI and inspected parsing, path resolution, image and timeline logic. Reviewer files lived in a temporary directory. Python 3 and Pillow 13.0.0 were available.

```sh
python3 -B -m unittest -q
python3 -B atlas_audit.py examples/ready.vtt --end 00:10.000 --format json
python3 -B atlas_audit.py examples/damaged.vtt --end 00:10.000 --format json
```

Five tests passed. Independently opened the 240×120 JPEG, saved each verified sample rectangle as PNG, reopened each crop, and compared its dimensions with the JSON. The ready track exited 0. The damaged track exited 1 with crop-bounds at line 6, missing at line 9, a 2.000–2.500 s overlap and a 5.000–5.750 s gap. On a one-second track the corner crop `239,119,1,1` passed and a requested end of 1.001 s exposed a 1 ms gap. Both half-open boundary decisions agree with the fixtures.

**Revision requested.** A valid percent-encoded crop on the same JPEG is rejected. Copy the published JPEG to `img.jpg` beside this file and run `python3 atlas_audit.py encoded.vtt --format json`.

```text
WEBVTT

00:00.000 --> 00:01.000
img.jpg#xywh=pixel%3A0%2C0%2C120%2C60
```

Observed exit 1 and issue `fragment` at line 3. The decoded crop is [0, 0, 120, 60] and should verify. The URI standard separates literal name–value delimiters before decoding the name and value; decoding the whole fragment first would misinterpret an encoded equals or ampersand. Preserve rejection of malformed escapes and unsupported units. Test the literal and encoded forms for identical results, plus an invalid escape. [Media Fragments URI §5.1.1](https://www.w3.org/TR/media-frags/#processing-name-value-components)
