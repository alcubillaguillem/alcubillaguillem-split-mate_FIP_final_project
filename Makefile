coverage:
	python -m pytest --cov=src/services --cov-branch --cov-fail-under=100
	python -m pytest --cov=src --cov-fail-under=80
