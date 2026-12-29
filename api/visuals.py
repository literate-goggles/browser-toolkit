"""Finite data only. Neither expressions nor markup are executable."""
import math
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Visual(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    kind: Literal["graph", "line", "bar", "scatter", "geometry", "distribution",
                  "matrix", "table", "heatmap", "grpo", "ppo", "integration",
                  "projection", "descent", "conditional", "figure", "prefixes",
                  "token", "ess", "pass", "failure", "handoff", "parallel", "curvature"]
    caption: str = Field(min_length=3, max_length=450)
    labels: list[str] = Field(max_length=16)
    values: list[list[float]] = Field(max_length=80)
    measured: bool
    reference: str = Field(max_length=150)

    @model_validator(mode="after")
    def check_data(self):
        if any(len(x) > 90 for x in self.labels):
            raise ValueError("Label too long")
        if any(len(row) > 16 or any(not math.isfinite(x) or abs(x) > 1e15 for x in row)
               for row in self.values):
            raise ValueError("Bad visual data")
        if self.measured and not self.reference.strip():
            raise ValueError("Measurements need a source")
        if self.kind == "graph":
            if not 2 <= len(self.labels) <= 10 or not self.values or any(
                len(row) != 2 or any(not x.is_integer() or not 0 <= x < len(self.labels)
                                     for x in row) for row in self.values):
                raise ValueError("Invalid edges")
        elif self.kind in ("matrix", "heatmap", "table"):
            if not self.values or not self.values[0] or len({len(row) for row in self.values}) != 1:
                raise ValueError("Ragged matrix")
        elif self.kind in ("line", "bar", "scatter", "geometry", "distribution"):
            if not self.values or any(len(row) != 2 for row in self.values):
                raise ValueError("Expected x,y pairs")
            if self.kind == "distribution" and any(y < 0 for x, y in self.values):
                raise ValueError("Negative probability")
        elif self.kind != "figure" and self.measured:
            raise ValueError("Illustrative demos only")
        return self


def safe_visual(value):
    if value is not None:
        try:
            return Visual.model_validate(value)
        except ValueError:
            return None
    return None


GUIDE = """
Choose a visual only if it teaches faster than prose or equations on a phone.
Use null otherwise. No decoration. Keep caption short, notation consistent and
labels short. Verify every value. Mark synthetic examples and simplifications
measured=false. Never invent or interpolate missing experimental measurements;
measured=true requires exact numbers and a reference. Use reference for the
original figure/table number when applicable, otherwise an empty string.
graph: labels are 2-10 nodes in logical order; values are directed [from,to]
zero-based index pairs for an architecture, flowchart, tree or computation graph.
line/bar/scatter/distribution/geometry: values are ordered [x,y] pairs;
labels first x then y axis. geometry joins points. matrix/heatmap/table:
rectangular numeric rows, labels are column names. Prefer small worked examples.
For a matched interactive illustration only, use these built-in demos with
empty labels and values: grpo (normalize rewards 0,1,1,r), ppo (clipped
surrogate), conditional (Bayes tree), integration (area under x² from 0 to b),
projection (project (3,2) onto a rotating unit vector), descent (gradient
descent on x²/2), prefixes (teacher path vs student detours), token (log teacher/student
probability), ess (weights 1,1,1,w), pass (pass@k for q=.5 vs equal mixture
of .1 and .9), failure (12 iid binary trials), handoff (two stages with
communication cost), parallel (critical path of three workers), curvature
(loss γu²−(u−1)²). Do not use a preset for a different function or claim its
illustrative parameters are the actual solution.
"""
