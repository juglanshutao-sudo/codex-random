// Rebuild after an intentional print-format revision. Node 22.7+.
import { createHash } from "node:crypto";
import { COUNTS, PITCHES, printLayout } from "../folio.js";

const fingerprints={};
for (const count of COUNTS) {
  for (const pitch of PITCHES) {
    fingerprints[count+"/"+pitch]=createHash("sha256").update(printLayout(count,pitch)).digest("hex");
  }
}
process.stdout.write(JSON.stringify(fingerprints,null,2)+"\n");
