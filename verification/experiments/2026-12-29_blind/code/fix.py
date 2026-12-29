"""Developer hypotheses. Apply to a fresh copy of the offline challenge only."""
from pathlib import Path
import sys
edits=[
("app/mode.c","in->now >= (ctx->fault_free_since + MODE_SAFE_RECOVERY_MS)","time_elapsed(in->now, ctx->fault_free_since, MODE_SAFE_RECOVERY_MS)"),
("app/health.c","m->misses[i] /= 2u;","m->misses[i] = 0u;"),
("services/faultmgr.c","(count > 0) ? 0 :","(count > 0) ? -1 :"),
("app/sensors.c","f->samples[(f->next + 1u) % SENS_FILTER_LEN]","f->samples[f->next]"),
("services/e2e.c","(st->last_counter + 1u) % E2E_COUNTER_MASK","(st->last_counter + 1u) & E2E_COUNTER_MASK"),
("services/isotp.c","raw < ST_MIN_US_LAST","raw <= ST_MIN_US_LAST"),
("app/thermal.c","u >= c->out_max","u > c->out_max"),
]
def fix(root):
    for name,wrong,right in edits:
        path=root/name
        data=path.read_text()
        if data.count(wrong)!=1:
            raise ValueError(name)
        path.write_text(data.replace(wrong,right))
if __name__=='__main__':
    fix(Path(sys.argv[1]))
