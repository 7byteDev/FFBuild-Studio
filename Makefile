.PHONY: test lint plan doctor
test:
	python3 -m unittest discover -s tests -v
lint:
	find . -type f \( -name '*.sh' -o -name ffbuild -o -name inspect-ffmpeg \) -print0 | xargs -0 -n1 bash -n
	python3 -m compileall -q tools tests
	python3 -m json.tool config/capabilities.json >/dev/null
	python3 -m json.tool config/recipe-candidates.json >/dev/null
plan:
	./ffbuild plan --version 8.1 --os multi --arch both
doctor:
	./ffbuild doctor
