# Research and design decisions • 2026-12-02

| Reference inspected | Existing capability and concrete demand | Scope decision |
| --- | --- | --- |
| [Tridgell & Mackerras, The rsync algorithm, rolling checksum](https://rsync.samba.org/tech_report/node3.html) | Efficiently update candidate matching at every target offset using outgoing and incoming bytes. This addresses shifted matches during synchronization. | Use a two-sum rolling key with exact local byte confirmation. Local revision files allow direct extension without a network exchange. |
| [IETF RFC 3284, sections 3, 4 and 6](https://www.rfc-editor.org/rfc/rfc3284) | Portable differencing encodes ADD, RUN and COPY with windows and separate data, instruction and address arrays. | VLM1 is an independent fixed-width teaching format. Readers can hand-decode a file with two opcodes. Interoperability with VCDIFF is outside its scope. |
| [Git, gitformat-pack, deltified representation](https://git-scm.com/docs/gitformat-pack) | Packed version histories use a base object plus copy and inserted-data instructions to store deltas. | Use a standalone file naming the exact source and result by digest. Keep pack indexes, object types and delta chains outside the reader. |

These sources document concrete use in synchronization, data interchange and version storage. They do not measure demand for this particular teaching CLI. All implementation code, demo bytes and tests were written for this project. We linked the references and paraphrased their design, without bundling upstream software, documents or data. The original project code and fixtures are released under the accompanying [MIT license](../LICENSE).
