# Third-party licenses

## fireworks-tech-graph
- https://github.com/yizhiyanhua-ai/fireworks-tech-graph — MIT License, Copyright (c) 2025 fireworks-tech-graph contributors.
- The form and the palette of this plugin started from it. No file of it is included; see `UPSTREAM.md`.

## Pretendard
- https://github.com/orioncactus/pretendard v1.3.9 — SIL Open Font License 1.1, Copyright (c) 2021 Kil Hyung-jin.
- `PretendardVariable.woff2` is bundled unchanged in `skills/motion-diagram/assets/fonts/`, with the licence text next to it. In the files it makes, text is drawn as outlines; no font is embedded.

## AWS Architecture Icons
- Terms: https://aws.amazon.com/architecture/icons/ — Copyright Amazon Web Services, Inc. or its affiliates. Not covered by the MIT licence of this plugin.
- Release 07312026, 812 SVG files, unchanged and packed into `skills/motion-diagram/assets/aws-icons/aws-icons.json.gz`.
- Provided by AWS for use in architecture diagrams. The icons must not be altered, recoloured, or used to imply AWS sponsorship. The generator leaves out only titles, ids and clip frames that cut nothing off, and writes the same colours as `rgb()`.
- The Amazon Bedrock AgentCore resource icons of `aws-diagram-design` were traced from pictures and are not in the official package, so they are not included here.

## Installed on demand, not bundled
`motion_diagram.py setup` downloads these from the Python package index into a private environment. They keep their own licences.
- fontTools (MIT), Brotli (MIT), Pillow (MIT-CMU), resvg_py (MIT).
- imageio-ffmpeg (BSD-2-Clause), only when the computer has no ffmpeg. It brings an ffmpeg program, which is under the GPL.
