.PHONY: setup run test pipeline-demo clean

setup:
	pip install -r requirements.txt

run:
	streamlit run app.py

test:
	pytest tests/ -v

pipeline-demo:
	python -m grammaforge.cli --dsl examples/workflow_dsl --n 50 --backend mock

pipeline-query:
	python -m grammaforge.cli --dsl examples/query_dsl --n 50 --backend mock

clean:
	rmdir /S /Q runs 2>nul || true
