// Optional interoperability check using the JDK's Standard MIDI File reader.
import java.io.File;
import javax.sound.midi.*;

class CheckMidi {
    public static void main(String[] paths) throws Exception {
        for (String path : paths) {
            Sequence sequence = MidiSystem.getSequence(new File(path));
            int attacks = 0;
            for (Track track : sequence.getTracks()) {
                for (int i = 0; i < track.size(); i++) {
                    MidiMessage message = track.get(i).getMessage();
                    if (message instanceof ShortMessage note &&
                        note.getCommand() == ShortMessage.NOTE_ON && note.getData2() > 0) {
                        attacks++;
                    }
                }
            }
            System.out.printf("%s ppq=%d ticks=%d microseconds=%d attacks=%d%n",
                path, sequence.getResolution(), sequence.getTickLength(),
                sequence.getMicrosecondLength(), attacks);
        }
    }
}
