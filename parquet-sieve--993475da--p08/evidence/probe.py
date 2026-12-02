"""V0: falsify unsafe 'min=max implies no match for !=' with real Parquet."""
import io
import json
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

samples = [4.0, float('nan'), None, None, None, None]
rows = []
for write_statistics in (True, False):
    buffer = io.BytesIO()
    pq.write_table(pa.table({"reading": pa.array(samples, type=pa.float64())}),
                   buffer, row_group_size=3, write_statistics=write_statistics)
    f = pq.ParquetFile(buffer)
    for i in range(f.num_row_groups):
        stat = f.metadata.row_group(i).column(0).statistics
        col = f.read_row_group(i).column(0)
        matched = pc.sum(pc.not_equal(col, 4.0)).as_py() or 0
        rows.append(dict(statistics=write_statistics, group=i,
                         low=stat.min if stat and stat.has_min_max else None,
                         high=stat.max if stat and stat.has_min_max else None,
                         nulls=stat.null_count if stat else None,
                         actual_not_equal_4=matched))
assert rows[0]["low"] == rows[0]["high"] == 4 and rows[0]["actual_not_equal_4"] == 1
assert rows[1]["nulls"] == 3 and rows[2]["low"] is None
print(json.dumps(rows, indent=2))
