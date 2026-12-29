"""Re-solve the existing edition in place. Never draw or complete exercises."""
import asyncio
import sys
from pathlib import Path
from api.main import daily_math_service as math
from api.daily_math import GeneratedSubjectPractice
from api.research_batch import advance


async def refresh(day):
    digest = math._current_digest(math._load_state())
    if not digest or digest.date != day:
        raise ValueError("Wrong math edition")
    sources = {s["id"]: s for s in math.sources}
    requests = {}
    exercises = {}
    for subject in digest.subjects:
        for problem in subject.problems:
            row = dict(id=problem.exerciseId, statement=problem.statement, illustration=problem.illustration)
            exercises[problem.id] = problem.exerciseId
            requests[problem.id] = math._request(sources[subject.subjectId], {str(problem.page): row})

    def validate(key, data):
        answer, = GeneratedSubjectPractice.model_validate(data).problems
        if answer.invalid or answer.exerciseId != exercises[key]:
            raise ValueError("Invalid answer")
        return answer.model_dump(mode="json", include={"hint", "hintVisual", "solutionSteps", "finalAnswer"})

    path = Path("api/.batches") / f"math-{day}.json"
    while True:
        results = await advance(path, math.batch, requests, validate)
        if results is not None:
            if "--apply" in sys.argv:
                state = math._load_state()
                current = state["current"]
                if current["date"] != day or set(results) != set(requests):
                    raise ValueError("Incomplete results or edition changed")
                for subject in current["subjects"]:
                    for problem in subject["problems"]:
                        problem.update(results[problem["id"]])
                if not math._current_digest(state):
                    raise ValueError("Invalid refreshed solutions")
                math._save_state(state)
            print(len(results), "solutions prepared")
            return
        await asyncio.sleep(30)


if __name__ == "__main__":
    asyncio.run(refresh(sys.argv[1]))
