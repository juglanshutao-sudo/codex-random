// Read a performance with the JDK's independent SMF implementation.
import java.io.File;
import java.util.*;
import javax.sound.midi.*;

class MidiRead {
    public static void main(String[] args) throws Exception {
        File file = new File(args[0]);
        Sequence sequence = MidiSystem.getSequence(file);
        if (sequence.getDivisionType() != Sequence.PPQ) throw new Exception("Expected PPQ");
        System.out.printf("format=%d ppq=%d tracks=%d ticks=%d%n",
            MidiSystem.getMidiFileFormat(file).getType(), sequence.getResolution(),
            sequence.getTracks().length, sequence.getTickLength());
        for (Track track : sequence.getTracks()) {
            String name = "";
            Map<Integer, long[]> pressed = new HashMap<>();
            for (int i=0; i<track.size(); i++) {
                MidiEvent event = track.get(i);
                MidiMessage message = event.getMessage();
                if (message instanceof MetaMessage m) {
                    if (m.getType()==3) name = new String(m.getData(), java.nio.charset.StandardCharsets.UTF_8);
                    if (m.getType()==81) {
                        byte[] b = m.getData();
                        int tempo = ((b[0]&255)<<16) | ((b[1]&255)<<8) | (b[2]&255);
                        System.out.println("tempo_us="+tempo);
                    }
                }
                if (message instanceof ShortMessage msg) {
                    int key = msg.getChannel()*128 + msg.getData1();
                    if (msg.getCommand()==ShortMessage.NOTE_ON && msg.getData2()>0) {
                        if (pressed.put(key, new long[]{event.getTick(), msg.getData2()})!=null)
                            throw new Exception("duplicate on");
                    } else if (msg.getCommand()==ShortMessage.NOTE_OFF || msg.getCommand()==ShortMessage.NOTE_ON) {
                        long[] on = pressed.remove(key);
                        if (on==null || on[0]>=event.getTick()) throw new Exception("bad release");
                        System.out.printf("%s\t%d\t%d\t%d\t%d\t%d%n", name, msg.getChannel()+1,
                            on[0],event.getTick(),msg.getData1(),on[1]);
                    }
                }
            }
            if (!pressed.isEmpty()) throw new Exception("stuck notes");
        }
    }
}
