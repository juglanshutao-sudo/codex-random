import javax.sound.midi.*;
import java.io.File;

// Independent reader supplied by OpenJDK. Prints every paired note with its ticks.
class MidiProbe {
    public static void main(String[] args) throws Exception {
        File file = new File(args[0]);
        Sequence seq = MidiSystem.getSequence(file);
        System.out.printf("format=%d tracks=%d ppq=%d end=%d%n",
            MidiSystem.getMidiFileFormat(file).getType(), seq.getTracks().length,
            seq.getResolution(), seq.getTickLength());
        int index = -1;
        for (Track track : seq.getTracks()) {
            index++;
            long[][] open = new long[16][128];
            for (long[] row : open) java.util.Arrays.fill(row, -1L);
            for (int i = 0; i < track.size(); i++) {
                MidiEvent ev = track.get(i);
                if (ev.getMessage() instanceof ShortMessage m) {
                    int c = m.getChannel(), p = m.getData1();
                    if (m.getCommand() == 0x90 && m.getData2() > 0) {
                        if (open[c][p] >= 0) throw new AssertionError("duplicate onset");
                        open[c][p] = ev.getTick();
                    } else if (m.getCommand() == 0x80 || (m.getCommand() == 0x90 && m.getData2() == 0)) {
                        if (open[c][p] < 0 || open[c][p] >= ev.getTick()) throw new AssertionError("wrong release");
                        System.out.printf("%d %d %d %d %d%n", index, c, p, open[c][p], ev.getTick());
                        open[c][p] = -1;
                    }
                }
            }
            for (long[] row : open)
                for (long t : row)
                    if (t >= 0) throw new AssertionError("stuck note");
        }
    }
}
