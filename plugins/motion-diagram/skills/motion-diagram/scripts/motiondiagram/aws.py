"""The official AWS Architecture Icons, found by name and drawn exactly as AWS drew them.

The files of the official package lie unchanged in assets/aws-icons/. AWS allows their use in architecture diagrams
and forbids changing them, so nothing here takes a colour, and `checks` stops on an icon that is turned, stretched,
cut off or too small. A name that is not in the package is an error: there is no substitute drawing.
"""
from __future__ import annotations

import difflib
import gzip
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import quoteattr

from .colors import color, rgb

PACK = Path(__file__).resolve().parents[2] / "assets" / "aws-icons" / "aws-icons.json.gz"
MARK = "data-aws-icon"              # the attribute by which an icon is found again in a drawing
SMALLEST = 16                       # pixels; below this an icon cannot be told apart

# Short names in daily use, for services whose official file is called something else. Left: letters and digits only.
SHORT = {
    "ec2": "Arch_Amazon-EC2", "ecs": "Arch_Amazon-Elastic-Container-Service", "eks": "Arch_Amazon-Elastic-Kubernetes-Service",
    "ecr": "Arch_Amazon-Elastic-Container-Registry", "s3": "Arch_Amazon-Simple-Storage-Service",
    "s3glacier": "Arch_Amazon-Simple-Storage-Service-Glacier", "glacier": "Arch_Amazon-Simple-Storage-Service-Glacier",
    "ebs": "Arch_Amazon-Elastic-Block-Store", "dms": "Arch_AWS-Database-Migration-Service", "elb": "Arch_Elastic-Load-Balancing",
    "vpc": "Arch_Amazon-Virtual-Private-Cloud", "sqs": "Arch_Amazon-Simple-Queue-Service", "sns": "Arch_Amazon-Simple-Notification-Service",
    "ses": "Arch_Amazon-Simple-Email-Service", "sagemakerai": "Arch_Amazon-SageMaker-AI", "opensearch": "Arch_Amazon-OpenSearch-Service",
    "msk": "Arch_Amazon-Managed-Streaming-for-Apache-Kafka", "mwaa": "Arch_Amazon-Managed-Workflows-for-Apache-Airflow",
    "firehose": "Arch_Amazon-Data-Firehose", "kinesisdatafirehose": "Arch_Amazon-Data-Firehose",
    "kinesisdataanalytics": "Arch_Amazon-Managed-Service-for-Apache-Flink", "quicksight": "Arch_Amazon-Quick", "quicksuite": "Arch_Amazon-Quick",
    "iam": "Arch_AWS-Identity-and-Access-Management", "kms": "Arch_AWS-Key-Management-Service", "acm": "Arch_AWS-Certificate-Manager",
    "lambdafunction": "Res_AWS-Lambda_Lambda-Function", "ec2instance": "Res_Amazon-EC2_Instance",
    "applicationloadbalancer": "Res_Elastic-Load-Balancing_Application-Load-Balancer", "alb": "Res_Elastic-Load-Balancing_Application-Load-Balancer",
    "networkloadbalancer": "Res_Elastic-Load-Balancing_Network-Load-Balancer", "nlb": "Res_Elastic-Load-Balancing_Network-Load-Balancer",
    "s3bucket": "Res_Amazon-Simple-Storage-Service_Bucket", "vpcgroup": "Virtual-private-cloud-VPC",
}
# Frames of the official groups: (colour, dashed, badge). Two of them have no badge.
GROUPS = {
    "AWS Cloud": ("#242F3E", False, "AWS-Cloud"), "AWS account": ("#E7157B", False, "AWS-Account"), "Region": ("#00A4A6", True, "Region"),
    "Availability Zone": ("#00A4A6", True, None), "VPC": ("#8C4FFF", False, "Virtual-private-cloud-VPC"),
    "Private subnet": ("#00A4A6", False, "Private-subnet"), "Public subnet": ("#7AA116", False, "Public-subnet"),
    "Security group": ("#DD344C", True, None), "Auto Scaling group": ("#ED7100", True, "Auto-Scaling-group"),
    "Corporate data center": ("#7D8998", False, "Corporate-data-center"),
}


class UnknownIcon(ValueError):
    """There is no official icon of this name; the message says which ones come close."""


@dataclass(frozen=True)
class Icon:
    name: str                       # the name of the official file, without .svg
    kind: str                       # service, resource, group or category
    side: float                     # width and height it is drawn in
    body: str                       # everything inside its <svg>, colours written so that no page turns them
    colors: tuple                   # the colours it is made of, as #rrggbb
    plate: bool                     # does it bring its own square, so that it can stand on any page


@lru_cache(maxsize=1)
def _pack() -> dict[str, str]:
    """{official file name: "kind\0svg"}. Two services lie in two categories, each time in the colour of the category; their names begin with it."""
    if not PACK.is_file():
        raise UnknownIcon(f"the AWS icons are missing from this skill: {PACK}")
    icons = json.loads(gzip.decompress(PACK.read_bytes()))["icons"]
    count = Counter(path.rsplit("/", 1)[1] for path in icons)
    return {path.rsplit("/", 1)[1] if count[path.rsplit("/", 1)[1]] == 1 else path.split("/", 1)[1]: path.split("/", 1)[0] + "\0" + svg for path, svg in icons.items()}


def _plain(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def short(name: str) -> str:
    """An official file name as people say it: Arch_AWS-Lambda_48 is AWS Lambda."""
    bare = re.sub(r"^(Arch-Category|Arch|Res)_", "", re.sub(r"_(48|32)(_Light)?(?=$|_)", "", name.rsplit("/", 1)[-1]))
    return bare.replace("-", " ").replace("_", " / ")


def _resource(name: str, said: str) -> set[str]:
    """How people say a part of a service: the short name of the service and the part, S3 Object, or the part alone when the
    service is already in its name, S3 Vectors. The part alone without its service, such as Snapshot, says too little."""
    if not name.startswith("Res_") or said.count(" / ") != 1:
        return set()
    service, part = said.split(" / ")
    service, part = re.sub(r"^(AWS|Amazon) ", "", service), re.sub(r"^(AWS|Amazon) ", "", part)
    called = {_plain(service), *(alias for alias, full in SHORT.items() if full == "Arch_" + name.split("_")[1])}
    return {alias + _plain(part) for alias in called} | ({part} if any(_plain(part).startswith(alias) for alias in called) else set())


@lru_cache(maxsize=1)
def _names() -> dict[str, list[str]]:
    """{letters and digits of a way to write it: official names}, the vendor's name may be left out."""
    found: dict[str, list[str]] = {}
    for name in sorted(_pack(), key=lambda n: ("Arch_" not in n, n)):
        said = short(name)
        for way in {name, name.rsplit("/", 1)[-1], re.sub(r"_(48|32)(?=$|_)", "", name), said, re.sub(r"^(AWS|Amazon) ", "", said), *_resource(name, said)}:
            if name not in found.setdefault(_plain(way), []):
                found[_plain(way)].append(name)
    return found


def find(name: str) -> str:
    """The official file name for a full or short name. Close is not enough."""
    wanted, names = _plain(str(name).removesuffix(".svg")), _names()
    bare = re.sub(r"^(aws|amazon)", "", wanted)
    alias = SHORT.get(wanted) or SHORT.get(bare)
    fits = names.get(wanted) or (names.get(_plain(alias)) if alias else names.get(bare))
    if fits:
        services = [n for n in fits if "Arch_" in n]
        if len(fits) == 1 or len(services) == 1:
            return (services or fits)[0]
        raise UnknownIcon(f"{name!r} can be {', '.join(fits)}; write one of these names")
    words = [_plain(w) for w in re.split(r"[^A-Za-z0-9]+", str(name)) if len(w) > 4 and w.lower() != "amazon"]
    near = ([n for n in _pack() if wanted and wanted in _plain(n)] or [names[k][0] for k in difflib.get_close_matches(wanted, names, 5, .7)]
            or sorted((n for n in _pack() if any(w in _plain(n) for w in words)), key=lambda n: ("Arch_" not in n, n)))
    hint = f"the closest are {', '.join(dict.fromkeys(near[:6]))}" if near else "nothing comes close"
    raise UnknownIcon(f"there is no official AWS icon called {name!r}; {hint}. Look one up with `motion_diagram.py icons WORD`; "
                      "when the package has none, give the part a name without an icon, do not draw one")


def listed(words: list[str]) -> list[tuple[str, str]]:
    """(kind, official name) of every icon whose name holds all the words; an alias counts too."""
    out = [(value.split("\0", 1)[0], name) for name, value in _pack().items() if all(_plain(w) in _plain(name) for w in words)]
    alias = SHORT.get(_plain("".join(words)))
    if alias:
        name = find(alias)
        out = [(_pack()[name].split("\0", 1)[0], name)] + [one for one in out if one[1] != name]
    return out


def fixed(value: str) -> str:
    """The same colour in a notation that `Page.paint` leaves alone, so it is the same on every page."""
    return "rgb({},{},{})".format(*rgb(value))


@lru_cache(maxsize=256)
def icon(name: str) -> Icon:
    """Its drawing without title and ids. Clip paths go too: in this package they are frames that cut nothing off,
    and tests/test_aws_icons.py compares every icon with the file it comes from, pixel by pixel."""
    official = find(name)
    kind, svg = _pack()[official].split("\0", 1)
    root = ET.fromstring(svg.encode())
    side = float(root.get("viewBox").split()[2])
    colors: list[str] = []

    def write(node, top=False) -> str:
        tag = node.tag.split("}")[-1]
        if tag in ("title", "defs", "desc"):
            return ""
        given = {k: v for k, v in node.attrib.items() if k != "id" and k != "clip-path" and "}" not in k}
        if top:                             # what the outer <svg> says about colours holds for everything in it
            tag, given = "g", {k: v for k, v in given.items() if k in ("fill", "stroke", "fill-rule")}
        for key in ("fill", "stroke"):
            if key in given:
                if given[key] != "none":
                    colors.append(color(given[key]))
                    given[key] = fixed(given[key])
        return f"<{tag}{''.join(f' {k}={quoteattr(v)}' for k, v in given.items())}>{''.join(map(write, node))}</{tag}>"
    body = write(root, top=True)
    return Icon(official, kind, side, body, tuple(dict.fromkeys(colors)), kind != "resource")


def drawn(name: str, x: float, y: float, size: float) -> str:
    """The icon with its middle at (x, y), as wide as `size`."""
    one = icon(name)
    k = size / one.side
    return f'<g {MARK}={quoteattr(one.name)} transform="translate({x - size / 2:.2f} {y - size / 2:.2f}) scale({k:.5f})">{one.body}</g>'
