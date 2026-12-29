"""Finite data only. Neither expressions nor markup are executable."""
import math
import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Visual(BaseModel):
    kind: Literal["graph", "line", "bar", "scatter", "geometry", "distribution",
                  "matrix", "table", "heatmap", "grpo", "ppo", "integration",
                  "projection", "descent", "conditional", "figure", "prefixes",
                  "token", "ess", "pass", "failure", "handoff", "parallel", "curvature"]
    caption: str = Field(min_length=3, max_length=450)
    labels: list[str] = Field(max_length=16)
    rowLabels: list[str] = Field(default_factory=list, max_length=80)
    values: list[list[float]] = Field(max_length=80)
    measured: bool
    reference: str = Field(max_length=150)

    # Strict Batch schemas require all fields; old saved visuals omit rowLabels.
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False,
                              json_schema_extra=lambda s: s.update(required=list(s["properties"])))

    @model_validator(mode="after")
    def check_data(self):
        if self.rowLabels and (self.kind not in ("matrix", "heatmap", "table")
                               or len(self.rowLabels) != len(self.values)
                               or any(not x.strip() or len(x) > 55 for x in self.rowLabels)):
            raise ValueError("Invalid row headings")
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


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Parameter(Strict):
    label: str = Field(min_length=1, max_length=50)
    low: float
    high: float
    step: float
    initial: float


class Layer(Strict):
    mark: Literal["curve", "area", "point", "segment", "arrow", "bar", "node"]
    color: Literal["primary", "secondary", "neutral"]
    label: str = Field(max_length=42)
    coords: list[str] = Field(min_length=1, max_length=4)
    stage: int = Field(ge=0, le=7)


class Readout(Strict):
    label: str = Field(min_length=1, max_length=55)
    formula: str


def check_formula(formula, names):
    depth = 0
    tokens = formula.split()
    if not 1 <= len(tokens) <= 64 or len(formula) > 400:
        raise ValueError("Invalid expression length")
    for t in tokens:
        if t in names:
            depth += 1
        elif t in ("sqrt", "abs", "exp", "log", "sin", "cos", "neg", "floor"):
            if depth < 1:
                raise ValueError("Missing operand")
        elif t in ("+", "-", "*", "/", "pow", "min", "max"):
            if depth < 2:
                raise ValueError("Missing operands")
            depth -= 1
        elif re.fullmatch(r"-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?", t) and abs(float(t)) <= 1e12:
            depth += 1
        else:
            raise ValueError("Unsupported token")
    if depth != 1:
        raise ValueError("Expected one result")


class Scene(Strict):
    kind: Literal["scene"]
    caption: str = Field(min_length=3, max_length=450)
    reference: str = Field(max_length=150)
    measured: Literal[False]
    bounds: list[float] = Field(min_length=4, max_length=4)
    axes: list[str] = Field(max_length=2)
    parameters: list[Parameter] = Field(max_length=3)
    steps: list[str] = Field(max_length=8)
    layers: list[Layer] = Field(min_length=1, max_length=24)
    readouts: list[Readout] = Field(max_length=5)

    @model_validator(mode="after")
    def check_scene(self):
        x0, x1, y0, y1 = self.bounds
        if not (x0 < x1 and y0 < y1 and max(map(abs, self.bounds)) <= 1e12):
            raise ValueError("Invalid bounds")
        if len(self.axes) == 1 or any(len(s) > 160 for s in self.axes + self.steps):
            raise ValueError("Invalid labels")
        for p in self.parameters:
            if not (p.low <= p.initial <= p.high and 0 < p.step <= p.high - p.low <= 1e9
                    and (p.high - p.low) / p.step <= 10000):
                raise ValueError("Invalid slider")
        names = set("abc"[:len(self.parameters)]) | {"pi", "s"}
        for layer in self.layers:
            curve = layer.mark in ("curve", "area")
            count = 1 if curve else 4 if layer.mark in ("arrow", "segment") else 2
            if len(layer.coords) != count or layer.stage >= max(1, len(self.steps)):
                raise ValueError("Invalid mark")
            for expression in layer.coords:
                check_formula(expression, names | {"x"} if curve else names)
        for value in self.readouts:
            check_formula(value.formula, names)
        return self


SCENE_GUIDE = """
Design your own illustrative interactive visual (kind scene) when it makes a hard
idea click. Think like an excellent technical tutor. Isolate the mechanism specific
to this example. Show what changes and what stays fixed. Use short labels on a
phone, no markup. Verify signs, units, endpoints and extreme parameter choices.
Use measured=false; never model a missing measurement. For exact reported data
prefer the original figure or a measured table. No need for a visual if prose wins.
Scene coordinates: bounds [xmin,xmax,ymin,ymax], y increases upwards. axes [x
label,y label] or [] for free layout. Up to 3 sliders (a,b,c in array order),
each with low, high, step, initial, label. A play button animates the first.
steps are optional explanatory frames. s is the zero-based current step. Layers
appear from their stage onward (0 for always). Primary and secondary contrast.
Each coords entry and readout formula is a space-separated POSTFIX expression:
numbers, a b c, pi, s, and x (only in curves), binary + - * / pow min max and
unary sqrt abs exp log sin cos neg floor. No other syntax. Example: '1 1 x - a pow -'
means 1-(1-x)^a. For curve or area use coords [y(x)] across x bounds, e.g.
['a x * neg exp a *']; area fills to zero. Use point, node or vertical bar
with [x,y], arrow or segment with [x1,y1,x2,y2]. Each coordinate is a string.
For diagrams use node labels under 16 chars and arrows ending at node boundaries.
Use readouts to show computed quantities. Avoid clutter and singularities.
"""


def safe_visual(value):
    if value is not None:
        try:
            return Scene.model_validate(value) if isinstance(value, Scene) or (isinstance(value, dict) and value.get("kind") == "scene") else Visual.model_validate(value)
        except ValueError:
            return None
    return None


GUIDE = SCENE_GUIDE + """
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
rectangular numeric rows, labels are column names. Put each method, dataset or group name in rowLabels in matching order, not only in the caption. Use [] for rowLabels if not applicable. Prefer small worked examples.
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
