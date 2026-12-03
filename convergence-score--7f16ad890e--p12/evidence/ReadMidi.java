import javax.sound.midi.*;
import java.io.File;
import java.util.*;

/** External SMF read-back. Uses Java Sound only and reads no JSON or TSV. */
class ReadMidi {
    public static void main(String[] args) throws Exception {
        Sequence s = MidiSystem.getSequence(new File(args[0]));
        TreeMap<Long, String> markers = new TreeMap<>();
        TreeMap<Long, List<String>> attacks = new TreeMap<>();
        int tempo = 0;
        int count = 0;
        for (Track tr : s.getTracks()) {
            for (int i = 0; i < tr.size(); i++) {
                MidiEvent e = tr.get(i);
                if (e.getMessage() instanceof MetaMessage m) {
                    if (m.getType() == 6) {
                        markers.put(e.getTick(), new String(m.getData(), java.nio.charset.StandardCharsets.UTF_8));
                    }
                    if (m.getType() == 81) {
                        byte[] d = m.getData();
                        tempo = (d[0] & 255) << 16 | (d[1] & 255) << 8 | d[2] & 255;
                    }
                } else if (e.getMessage() instanceof ShortMessage m
                        && m.getCommand() == ShortMessage.NOTE_ON && m.getData2() > 0) {
                    count++;
                    attacks.computeIfAbsent(e.getTick(), k -> new ArrayList<>())
                           .add("ch" + (m.getChannel()+1) + "/pitch" + m.getData1());
                }
            }
        }
        System.out.printf(Locale.ROOT, "tracks=%d ppqn=%d note_ons=%d end_seconds=%.6f%n",
                s.getTracks().length, s.getResolution(), count, s.getMicrosecondLength() / 1e6);
        for (var entry : markers.entrySet()) {
            long tick = entry.getKey();
            System.out.printf(Locale.ROOT, "%s tick=%d seconds=%.7f notes=%s%n", entry.getValue(), tick,
                    tick * (double)tempo / s.getResolution() / 1e6, attacks.get(tick));
        }
    }
}
