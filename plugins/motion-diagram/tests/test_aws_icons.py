"""Official AWS icons: found by name, drawn as AWS drew them, on every page and in every format."""
import gzip
import json
import re
import subprocess
import sys

import pytest

import motion_diagram as tool
from motiondiagram import aws, parts as p, scene, scenes
from motiondiagram.colors import Page
from motiondiagram.spec import build

SIBLING = tool.HERE.parents[3] / "aws-diagram-design/skills/aws-diagram-design/assets/aws-icons"
PACK = json.loads(gzip.decompress(aws.PACK.read_bytes()))


def diagram(draw, page="light", size=(200, 200), shape="open", ground=None):
    one = scene(seconds=3, still=2, backdrop=None, size=size)(draw)
    return build(dict(id="t", title="함수의 실행 과정", page=page, canvas=(960, 640), ground=ground,
                      cards=[dict(id="fn", name="함수", shape=shape, at=(480, 300), width=200, scene=one)]))


def faults(made):
    from motiondiagram import checks
    return [str(f) for f in checks.findings(made, motion=False) if "AWS" in str(f)]


# --- the package ---------------------------------------------------------------
def test_the_package_is_the_official_one():
    kinds = [path.split("/")[0] for path in PACK["icons"]]
    assert PACK["release"] == "07312026" and {k: kinds.count(k) for k in set(kinds)} == dict(service=305, resource=466, group=15, category=26)
    assert not [path for path in PACK["icons"] if "Res_Amazon-Bedrock-AgentCore" in path], "traced icons are not official"
    assert aws.PACK.stat().st_size < 900_000
    assert "must not be altered" in (aws.PACK.parent / "README.md").read_text(encoding="utf-8")


@pytest.mark.skipif(not SIBLING.is_dir(), reason="the plugin aws-diagram-design is not beside this one")
def test_the_files_are_those_of_the_sibling_plugin():
    for path, svg in PACK["icons"].items():
        assert (SIBLING / f"{path}.svg").read_text(encoding="utf-8") == svg, path


# --- names ---------------------------------------------------------------------
@pytest.mark.parametrize("said, official", [
    ("AWS Lambda", "Arch_AWS-Lambda_48"), ("lambda", "Arch_AWS-Lambda_48"), ("Arch_AWS-Lambda_48", "Arch_AWS-Lambda_48"), ("Arch_AWS-Lambda_48.svg", "Arch_AWS-Lambda_48"),
    ("Amazon S3", "Arch_Amazon-Simple-Storage-Service_48"), ("S3 Bucket", "Res_Amazon-Simple-Storage-Service_Bucket_48"), ("Users", "Res_Users_48_Light"),
    ("EC2 Auto Scaling", "Arch_Amazon-EC2-Auto-Scaling_48"), ("Region", "Region_32"),
    ("S3 Vectors", "Res_Amazon-Simple-Storage-Service_S3-Vectors_48"), ("Amazon S3 Vectors", "Res_Amazon-Simple-Storage-Service_S3-Vectors_48"),
    ("S3 Object", "Res_Amazon-Simple-Storage-Service_Object_48"), ("DynamoDB Accelerator", "Res_Amazon-DynamoDB_Amazon-DynamoDB-Accelerator_48"),
    ("EBS Snapshot", "Res_Amazon-Elastic-Block-Store_Snapshot_48"), ("VPC NAT Gateway", "Res_Amazon-VPC_NAT-Gateway_48"),
])
def test_names_people_use(said, official):
    assert aws.find(said) == official


def test_every_official_name_and_every_short_name_is_found():
    assert not [name for name in aws._pack() if aws.find(name) != name]
    assert all(aws.find(said) for said in aws.SHORT) and all(aws.find(badge) for *_, badge in aws.GROUPS.values() if badge)


def test_an_icon_that_exists_in_two_colours_has_to_be_named():
    with pytest.raises(aws.UnknownIcon, match="can be Analytics/Arch_Amazon-Kinesis-Video-Streams_48, Media-Services/Arch_"):
        aws.find("Kinesis Video Streams")
    assert aws.find("Media-Services/Arch_Amazon-Kinesis-Video-Streams_48") != aws.find("Analytics/Arch_Amazon-Kinesis-Video-Streams_48")


@pytest.mark.parametrize("said", ["Vectors", "Snapshot", "S3 Vector", "Object", "Instance"])
def test_a_part_of_a_name_is_not_guessed(said):
    """It fits several services, or is only close: the names are told, none is taken."""
    with pytest.raises(aws.UnknownIcon, match="can be .*Res_|the closest are .*Res_"):
        aws.find(said)


@pytest.mark.parametrize("said, hint", [("Dynamo", "Arch_Amazon-DynamoDB_48"), ("AgentCore Runtime", "Arch_Amazon-Bedrock-AgentCore_48"), ("Lamda", "Arch_AWS-Lambda_48"), ("Kubernetes Magic", "Kubernetes"), ("", "")])
def test_a_name_that_is_not_there_is_an_error_with_a_hint(said, hint):
    with pytest.raises(aws.UnknownIcon, match="there is no official AWS icon called") as told:
        aws.find(said)
    assert hint in str(told.value) and "do not draw one" in str(told.value)


def test_the_command_tells_a_wrong_name_without_a_traceback(tmp_path):
    (tmp_path / "diagram.py").write_text("from motiondiagram import scenes\nDIAGRAM = dict(title='a', cards=[dict(id='a', name='a', scene=scenes.aws_service('Lamda'))])\n")
    for command in (["check", str(tmp_path)], ["icons", "fluxcapacitor"]):
        run = subprocess.run([sys.executable, "-B", str(tool.HERE / "motion_diagram.py"), *command], capture_output=True, text=True)
        assert run.returncode and "official AWS icon" in run.stderr and "Traceback" not in run.stderr, run.stderr


def test_the_command_lists_names(capsys):
    assert tool.icons(tool.parser().parse_args(["icons", "s3"])) == 0
    assert capsys.readouterr().out.splitlines()[0].split() == ["service", "Arch_Amazon-Simple-Storage-Service_48"]


# --- shape and colour ------------------------------------------------------------
@pytest.mark.draws
def test_every_icon_looks_like_its_file():
    from PIL import ImageChops
    from motiondiagram import raster
    names = {path: name for path in PACK["icons"] for name in (path.rsplit("/", 1)[1], path.split("/", 1)[1]) if name in aws._pack()}
    assert len(names) == 812 == len(aws._pack())
    for path, svg in PACK["icons"].items():
        drawn = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96">{aws.drawn(names[path], 48, 48, 96)}</svg>'
        apart = ImageChops.difference(raster.image(svg, 96), raster.image(drawn, 96))
        assert max(high for _, high in apart.getextrema()) <= 20, path         # soft edges are rounded a little differently


@pytest.mark.parametrize("page", ["dark", "light", "#0f1f3d", "#faf6ef"])
def test_no_page_changes_a_colour(page):
    drawn = p.aws_icon("AWS Lambda", 50, 50) + p.aws_group("VPC", 0, 0, 90, 90).split("<text")[0]
    assert Page(page).paint(drawn) == drawn and "rgb(237,113,0)" in drawn and "rgb(140,79,255)" in drawn


def test_it_takes_no_colour():
    with pytest.raises(TypeError):
        p.aws_icon("AWS Lambda", 0, 0, 64, fill="#ff0000")


@pytest.mark.draws
def test_the_moving_svg_keeps_the_paths_as_they_are():
    from motiondiagram.film import Film
    made = diagram(lambda c: p.aws_icon("AWS Transform", 100, 100, 96) + p.circle(20 + 60 * c.u, 20, 5, p.GOLD))
    moving = Film(made).moving(4)
    for d in re.findall(r' d="([^"]+)"', next(svg for path, svg in PACK["icons"].items() if path.endswith("Arch_AWS-Transform_48"))):
        assert d in moving


# --- what the author may not do ----------------------------------------------------
@pytest.mark.draws
@pytest.mark.parametrize("draw, fault", [
    (lambda c: p.aws_icon("AWS Lambda", 100, 100, 96), None),
    (lambda c: p.group(p.aws_icon("AWS Lambda", 0, 0, 96), 100, 100, .5), None),
    (lambda c: p.group(p.aws_icon("AWS Lambda", 0, 0, 96), 100, 100, turn=20), "turned"),
    (lambda c: p.group(p.aws_icon("AWS Lambda", 0, 0, 96), 100, 100, (1, .8)), "stretched"),
    (lambda c: p.group(p.aws_icon("AWS Lambda", 0, 0, 96), 100, 100, (-1, 1)), "mirrored"),
    (lambda c: p.aws_icon("AWS Lambda", 20, 100, 96), "cut off"),
    (lambda c: p.window(c, "w", 40, 40, 80, 80, p.aws_icon("AWS Lambda", 40, 40, 96)), "cut off"),
    (lambda c: p.aws_icon("AWS Lambda", 100, 100, 12), "only 12 px"),
    (lambda c: p.aws_icon("AWS Lambda", 100, 100, 96) if c.t < 1 else p.group(p.aws_icon("AWS Lambda", 100, 100, 96), opacity=.5), "half transparent"),
])
def test_check_stops_on_a_changed_icon(draw, fault):
    found = faults(diagram(draw))
    assert (not found) if fault is None else (len(found) >= 1 and all(f.startswith("error") for f in found) and fault in found[0]), found


@pytest.mark.draws
def test_check_looks_at_discs_grounds_and_dark_pages():
    corner = lambda c: p.aws_icon("AWS Lambda", 100, 100, 160)
    assert not faults(diagram(corner)) and "cut off" in faults(diagram(corner, shape="round"))[0]
    assert "cut off" in faults(diagram(lambda c: "", ground=lambda g: p.aws_icon("AWS Lambda", 10, 200, 64)))[0]
    user = lambda c: p.aws_icon("Users", 100, 100, 96)
    assert not faults(diagram(user)) and "can hardly be seen" in faults(diagram(user, page="dark"))[0]


@pytest.mark.draws
def test_the_ready_scene_passes():
    from motiondiagram import checks
    plan = dict.fromkeys("takeaway parts steps moves why limit example facts form page".split(), "x")
    made = build(dict(id="t", title="함수의 실행 과정", page="light", canvas=(960, 640), ground=lambda g: p.aws_group("Region", 80, 110, 700, 400),
                      cards=[dict(id="fn", name="함수", shape="open", at=(480, 300), width=140, scene=scenes.aws_service("AWS Lambda"))]), plan)
    assert checks.findings(made) == []


def test_an_unknown_group_is_an_error():
    with pytest.raises(aws.UnknownIcon, match="the groups are AWS Cloud"):
        p.aws_group("Subnet", 0, 0, 10, 10)
    with pytest.raises(aws.UnknownIcon):
        scenes.aws_service("AWS Nothing")
