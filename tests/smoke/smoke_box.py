"""Hardware smoke test for the CAD stage: one small solid, STEP + STL export."""
from cadgen import build123d as bd
from cadgen import step, stl


@step(out="out/smoke_box.step")
@stl(out="out/smoke_box.stl")
def smoke_box():
    body = bd.Box(20, 20, 10)
    body = body.fillet(2, body.edges())
    body.label = "smoke_box"
    return body


if __name__ == "__main__":
    smoke_box()
