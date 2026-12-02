import javax.sound.midi.*;
import java.io.File;
import java.util.ArrayList;

class MidiInspect {
    public static void main(String[] args) throws Exception {
        for (String path : args) {
            Sequence seq = MidiSystem.getSequence(new File(path));
            System.out.printf("%s Java MIDI tracks=%d ppqn=%d endTick=%d%n",
                              path, seq.getTracks().length, seq.getResolution(), seq.getTickLength());
            for (Track track : seq.getTracks()) {
                var pitches = new ArrayList<Integer>();
                for (int n = 0; n < track.size(); n++) {
                    if (track.get(n).getMessage() instanceof ShortMessage s
                        && s.getCommand() == ShortMessage.NOTE_ON && s.getData2() > 0)
                        pitches.add(s.getData1());
                }
                if (!pitches.isEmpty()) System.out.println(pitches);
            }
        }
    }
}
