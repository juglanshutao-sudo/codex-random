import javax.sound.midi.*;
import java.io.File;
import java.nio.charset.StandardCharsets;

// A separate implementation of Standard MIDI Files (OpenJDK) reads the actual export.
class Decode {
    public static void main(String[] args) throws Exception {
        File f = new File(args[0]);
        Sequence sequence = MidiSystem.getSequence(f);
        System.out.printf("H\t%d\t%d\t%d\n", MidiSystem.getMidiFileFormat(f).getType(),
                          sequence.getResolution(), sequence.getTracks().length);
        int trackIndex = 0;
        for (Track track : sequence.getTracks()) {
            for (int j = 0; j < track.size(); j++) {
                MidiEvent event = track.get(j);
                String prefix = trackIndex + "\t" + event.getTick() + "\t";
                MidiMessage message = event.getMessage();
                if (message instanceof ShortMessage s) {
                    System.out.println(prefix + "m\t" + s.getStatus() + "\t" + s.getData1() + "\t" + s.getData2());
                } else if (message instanceof MetaMessage m) {
                    System.out.println(prefix + "x\t" + m.getType() + "\t" +
                        java.util.HexFormat.of().formatHex(m.getData()));
                } else throw new IllegalStateException("unexpected MIDI message");
            }
            trackIndex++;
        }
    }
}
