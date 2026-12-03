# proto/

Only Guillem's standalone file/Unicode module lives here now ([`test_encoding_text/`](test_encoding_text/), `make -C proto/test_encoding_text test`); the C protocol code, simulator and `teamc-node` moved to [`archive/proto/`](../archive/proto/) on 3-Dec-26 (see [`archive/README.md`](../archive/README.md)), so the guide's `make -C proto linux|encoding-e2e|e2e` commands are now `make -C archive/proto ...`.
