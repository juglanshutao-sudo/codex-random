import javax.sound.midi.*;
import java.io.File;
class Decode {
    public static void main(String[] args) throws Exception {
        var seq = MidiSystem.getSequence(new File(args[0]));
        int ppq = seq.getResolution(), mpq = 500000;
        long last = 0, microsTimesPpq = 0;
        for (var track : seq.getTracks())
          for (int i = 0; i < track.size(); ++i) {
            var event = track.get(i);
            microsTimesPpq += (event.getTick()-last)*mpq;
            last = event.getTick();
            var msg = event.getMessage();
            if (msg instanceof MetaMessage m && m.getType()==81) {
                var d = m.getData();
                mpq = (d[0]&255)*65536 + (d[1]&255)*256 + (d[2]&255);
            }
            if (msg instanceof ShortMessage m && m.getCommand()==144 && m.getData2()>0)
               System.out.println(microsTimesPpq + "/" + (ppq*1000000L));
          }
        System.err.println("JDK MIDI PPQ "+ppq+", ticks "+seq.getTickLength()+", length(us) "+seq.getMicrosecondLength());
    }
}
