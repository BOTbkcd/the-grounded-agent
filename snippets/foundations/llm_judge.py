"""Scoring Fernhill's replies: two code scorers, an LLM judge and a trust check.

The judges call a model (OPENAI_API_KEY); experiments/foundations/llm_judge.py records
the replies and runs them. Tests stand in for the model.

Each region below is shown on a page, so it must read on its own: only the standard
library, langchain-core, langchain-openai, pydantic and names defined inside the region
or shown before it on the page. On the page, `case` is one of the 22 golden-set cases
(a dict with `question`, `expected`, `support` and `source`), `reply` is what the
assistant answered, and `help_center` is the text block shown on the golden-set page.
"""

# region overlap_imports
import re
# endregion overlap_imports

# region imports
from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel
# endregion imports

from grounded.config import ROOT

help_center = (ROOT / "data" / "fernhill" / "help_center.txt").read_text()


# region substring
def substring_score(case, reply):
  return case["expected"].lower() in reply.lower()
# endregion substring


# region overlap
def overlap_score(case, reply):
  wanted = set(re.findall(r"\w+", case["expected"].lower()))
  found = set(re.findall(r"\w+", reply.lower()))
  return len(wanted & found) / len(wanted) >= 0.5
# endregion overlap


# region verdict
class Verdict(BaseModel):
  reason: str
  verdict: Literal["pass", "fail"]
# endregion verdict


# region judge_v1
def judge(case, reply):
  llm = ChatOpenAI(model="gpt-6.1-terra", use_responses_api=True, store=False)
  grader = llm.with_structured_output(Verdict)
  return grader.invoke(
    [
      SystemMessage(
        "You grade replies from a shop's support assistant. You get a question, "
        "the fact a correct reply must give, and the reply. Pass the reply if it "
        "gives that fact, in any wording. If the fact is 'Not present in the help "
        "center', pass the reply only if it says the answer is not available. "
        "Otherwise fail. Give your reason in one sentence."
      ),
      HumanMessage(
        f"Question: {case['question']}\n"
        f"Fact a correct reply must give: {case['expected']}\n"
        f"Reply: {reply}"
      ),
    ]
  )
# endregion judge_v1


# region judge_v2
def judge_against_help_center(case, reply, help_center):
  llm = ChatOpenAI(model="gpt-6.1-terra", use_responses_api=True, store=False)
  grader = llm.with_structured_output(Verdict)
  return grader.invoke(
    [
      SystemMessage(
        "You grade replies from a shop's support assistant. You get the help "
        "center, a question, the fact a correct reply must give, and the reply. "
        "Pass the reply if it gives that fact, in any wording. If the fact is "
        "'Not present in the help center', pass the reply only if it says the "
        "answer is not available. Fail the reply if it states anything the help "
        "center does not say, even if it also gives the fact. Otherwise fail. "
        "Give your reason in one sentence."
      ),
      HumanMessage(
        f"Help center:\n{help_center}\n\n"
        f"Question: {case['question']}\n"
        f"Fact a correct reply must give: {case['expected']}\n"
        f"Reply: {reply}"
      ),
    ]
  )
# endregion judge_v2


# region compare
def compare(cases, scores, labels):
  false_fails = [c["question"] for c, got, want in zip(cases, scores, labels) if want and not got]
  false_passes = [c["question"] for c, got, want in zip(cases, scores, labels) if got and not want]
  return false_fails, false_passes
# endregion compare
