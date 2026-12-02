import java.io.File;
import java.util.HashMap;
import javax.sound.midi.*;

class MidiWitness {
    public static void main(String[] args) throws Exception {
        var seq = MidiSystem.getSequence(new File(args[0]));
        System.out.printf("PPQ %d tracks %d ticks %d%n", seq.getResolution(), seq.getTracks().length, seq.getTickLength());
        for (int track = 1; track < seq.getTracks().length; track++) {
            Track tr = seq.getTracks()[track];
            var on = new HashMap<Integer, MidiEvent>();
            for (int i = 0; i < tr.size(); i++) {
                var event = tr.get(i);
                if (!(event.getMessage() instanceof ShortMessage msg)) continue;
                if (msg.getChannel() != track-1) throw new Exception("wrong channel");
                int key = msg.getData1();
                if (msg.getCommand() == ShortMessage.NOTE_ON && msg.getData2() != 0) {
                    if (on.put(key,event) != null) throw new Exception("unclosed pitch");
                } else if (msg.getCommand() == ShortMessage.NOTE_OFF || msg.getCommand() == ShortMessage.NOTE_ON) {
                    var from = on.remove(key);
                    if (from == null) throw new Exception("unpaired note off");
                    int velocity=((ShortMessage)from.getMessage()).getData2();
                    System.out.printf("%d %d %d %d %d%n",track,from.getTick(),event.getTick()-from.getTick(),key,velocity);
                }
            }
            if (!on.isEmpty()) throw new Exception("unclosed notes");
        }
    }
}
