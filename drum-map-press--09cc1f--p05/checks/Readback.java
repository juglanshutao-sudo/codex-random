import java.io.File;
import java.util.Arrays;
import java.util.HashMap;
import javax.sound.midi.*;

// Standard Java Sound decodes messages independently of the project parser.
class Readback {
    public static void main(String[] args) throws Exception {
        var src = MidiSystem.getSequence(new File(args[0]));
        var dst = MidiSystem.getSequence(new File(args[1]));
        var keys = new HashMap<Integer, Integer>();
        var rows = java.nio.file.Files.readAllLines(java.nio.file.Path.of(args[2]));
        for (String row : rows.subList(1, rows.size())) {
            var cols = row.split(",");
            keys.put(Integer.valueOf(cols[0]), Integer.valueOf(cols[1]));
        }
        if (src.getResolution() != dst.getResolution() || src.getTracks().length != dst.getTracks().length)
            throw new AssertionError("sequence layout");
        int trackNo = args.length > 3 ? Integer.parseInt(args[3]) : 2;
        int channel = args.length > 4 ? Integer.parseInt(args[4]) : 10;
        int count = 0, selected = 0, changed = 0, pressure = 0;
        for (int t = 0; t < src.getTracks().length; t++) {
            Track a = src.getTracks()[t], b = dst.getTracks()[t];
            if (a.size() != b.size()) throw new AssertionError("track length");
            for (int i = 0; i < a.size(); i++) {
                var x = a.get(i); var y = b.get(i);
                if (x.getTick() != y.getTick()) throw new AssertionError("tick");
                var expected = x.getMessage().getMessage();
                if (t == trackNo - 1 && x.getMessage() instanceof ShortMessage m && m.getChannel() == channel - 1 &&
                    (m.getCommand() == ShortMessage.NOTE_ON || m.getCommand() == ShortMessage.NOTE_OFF ||
                     m.getCommand() == ShortMessage.POLY_PRESSURE)) {
                    if (m.getCommand() == ShortMessage.POLY_PRESSURE) pressure++;
                    int key = keys.get(m.getData1());
                    if (key != m.getData1()) changed++;
                    expected[1] = (byte)key;
                    selected++;
                }
                if (!Arrays.equals(expected, y.getMessage().getMessage()))
                    throw new AssertionError("event mismatch track " + t + " event " + i);
                count++;
            }
        }
        System.out.printf("Java Sound readback: %d tracks, %d events, %d selected keyed messages (%d pressure), %d keys changed, all matched.%n",
                          src.getTracks().length, count, selected, pressure, changed);
    }
}
