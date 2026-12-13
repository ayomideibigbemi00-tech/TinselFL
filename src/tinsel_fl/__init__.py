"""Federated learning research layer for Tinsel (simulation only, for now).

This package sits on top of the core engine (``tinsel_edu``). The core engine
and the API never import it, so federated learning stays a separate layer.

What is here today (milestone 1):

* ``simulation``: synthetic schools whose learners answer real curriculum
  questions through the real recommender and question picker;
* ``calibration``: estimating each question's difficulty from answers, used
  local-only (one school's data) or centralised (every school's raw data);
* ``evaluation``: scoring each approach against the simulation's hidden truth.

Federated calibration (schools share per-question updates, never raw
answers) is the next milestone. Nothing here reads or writes a real school
database, and the mastery estimator is unchanged: calibration only proposes
better ``difficulty`` values for it to use.
"""
