GO ?= go
.PHONY: lint test build release-binaries
lint:
	bash -n install.sh ffbuild
	python3 -m py_compile engine/build.py
	$(GO) vet ./...
test:
	$(GO) test ./...
	python3 -m unittest discover -s tests -v
build:
	mkdir -p bin
	CGO_ENABLED=0 $(GO) build -buildvcs=false -trimpath -o bin/ffbuild-linux-$$(go env GOARCH) ./cmd/ffbuild
release-binaries:
	mkdir -p bin
	CGO_ENABLED=0 GOOS=linux GOARCH=amd64 $(GO) build -buildvcs=false -trimpath -ldflags="-s -w" -o bin/ffbuild-linux-amd64 ./cmd/ffbuild
	CGO_ENABLED=0 GOOS=linux GOARCH=arm64 $(GO) build -buildvcs=false -trimpath -ldflags="-s -w" -o bin/ffbuild-linux-arm64 ./cmd/ffbuild
	(cd bin && sha256sum ffbuild-linux-amd64 ffbuild-linux-arm64 > SHA256SUMS)
