"""Read recorded allocation evidence in the console's existing SQLite snapshot."""
import re

# Only export the known numeric measurements, keyed to the actual launch.
WINDOW = re.compile(r"blink starting \w+ (?P<width>\d+)x(?P<height>\d+)")
PA = re.compile(r"PA backing_kib=(?P<backing_kib>\d+) whole_kib=\d+ chunks=(?P<chunks>\d+) supers=\d+")
PD = re.compile(r"MEM phase=(?P<phase>start|gui|raster|html|platform|document|frame1|frame12) "
                r"pd=(?P<pd>\d+) caps=(?P<caps>\d+) anon=(?P<anon>\d+) none=(?P<none>\d+) "
                r"file=(?P<file>\d+) maps=(?P<maps>\d+) unmaps=(?P<unmaps>\d+)")
SOURCE = re.compile(r"MAPSRC phase=(?P<phase>start|gui|raster|html|platform|document|frame1|frame12) "
                    r"owner=(?P<owner>v8|pa|base|skia|other) anon=(?P<anon>\d+) file=(?P<file>\d+) largest=(?P<largest>\d+)")
HEAP = re.compile(r"HEAP frame=(?P<frame>\d+) used=(?P<used>\d+) total=(?P<total>\d+) "
                  r"phys=(?P<phys>\d+) external=(?P<external>\d+) cpp=(?P<cpp>\d+) "
                  r"committed=(?P<committed>\d+) present=(?P<present>[01])")


def read_allocations(db, tables):
    result = dict(samples=[], signals=[], rds=[])
    if "allocations" in tables:
        result["rds"] = [dict(r) for r in db.execute("""
            SELECT component, sum(allocs) AS allocs, sum(frees) AS frees,
                   sum(bytes*allocs) AS requested, sum(net_bytes) AS net
            FROM allocations GROUP BY component ORDER BY requested DESC""")]
    if "fleet_samples" not in tables:
        return result
    samples = {}
    for r in db.execute("SELECT * FROM fleet_samples ORDER BY id"):
        sample = samples[r["id"]] = dict(r, children=[])
        if "host" in tables:
            host = db.execute("SELECT us,rss FROM host WHERE us<=? ORDER BY us DESC LIMIT 1",
                              (r["end_us"],)).fetchone()
            if host:
                sample["host"] = dict(host)
    for r in db.execute("SELECT * FROM fleet_children ORDER BY sample,name"):
        samples[r["sample"]]["children"].append(dict(r))
    result["samples"] = list(samples.values())
    for r in db.execute("""
        SELECT e.id,e.us,e.line,e.component AS name,l.epoch
        FROM events AS e JOIN fleet_launch AS l
          ON e.component=l.app || '_ui' AND e.us >= l.start_us
         AND (l.retired_us IS NULL OR e.us < l.retired_us)
        WHERE e.line GLOB '*] blink starting *' OR e.line GLOB '*] PA backing_kib=*'
           OR e.line GLOB '*] MEM phase=*' OR e.line GLOB '*] HEAP frame=*'
           OR e.line GLOB '*] MAPSRC phase=*'
        ORDER BY e.id"""):
        prefix, _, body = r["line"].partition("] ")
        if prefix != "[init -> runtime -> fleet -> " + r["name"]:
            continue
        for kind, parser in (("window", WINDOW), ("pa", PA), ("pd", PD), ("heap", HEAP), ("source", SOURCE)):
            if m := parser.fullmatch(body):
                fields = {k: v if k in ("phase","owner") else int(v) for k, v in m.groupdict().items()}
                result["signals"].append(dict(kind=kind, name=r["name"], epoch=r["epoch"],
                                              us=r["us"], id=r["id"], **fields))
                break
    return result
