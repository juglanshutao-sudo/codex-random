import javax.sound.midi.*;
import java.nio.file.*;
import java.util.List;

/** 以 JDK 标准 MIDI 解析器逐音读取随附六钟谱。 */
class DecodeClassroom {
    static void require(boolean condition, String why) {
        if (!condition) throw new AssertionError(why);
    }

    public static void main(String[] args) throws Exception {
        Path dir = Path.of(args[0]);
        var file = dir.resolve("touch.mid").toFile();
        Sequence seq = MidiSystem.getSequence(file);
        require(MidiSystem.getMidiFileFormat(file).getType() == 0, "expected SMF 0");
        require(seq.getResolution() == 480 && seq.getDivisionType() == Sequence.PPQ, "timebase");
        Track track = seq.getTracks()[0];
        List<String> lines = Files.readAllLines(dir.resolve("rows.tsv"));
        int[] pitches = {57, 55, 53, 52, 50, 48};
        long tick = 0;
        int index = 0, cues = 0;
        long[] cueTicks = {7920, 17280, 26640};
        String[] cueText = {"single", "bob", "single"};
        boolean hasTempo = false, hasBells = false, hasEnd = false;
        for (int i=0; i<track.size(); i++) {
            MidiEvent event = track.get(i);
            if (event.getMessage() instanceof MetaMessage meta) {
                if (meta.getType() == 0x51) {
                    var data = meta.getData();
                    hasTempo = java.util.Arrays.equals(data, new byte[]{10, 44, 43});
                }
                if (meta.getType() == 0x07) {
                    require(cues < 3 && event.getTick() == cueTicks[cues], "cue tick");
                    require(new String(meta.getData(), java.nio.charset.StandardCharsets.UTF_8).equals(cueText[cues]), "cue text");
                    cues++;
                }
                if (meta.getType() == 0x2f) hasEnd = true;
                continue;
            }
            ShortMessage msg = (ShortMessage)event.getMessage();
            if (msg.getCommand() == ShortMessage.PROGRAM_CHANGE) {
                hasBells = msg.getData1() == 14;
                continue;
            }
            int row = (index/2)/6, place = (index/2)%6;
            String bells = lines.get(row+1).split("\t")[7];
            boolean on = index % 2 == 0;
            if (on && place == 0 && row%2 == 1) tick += 120;
            require(msg.getData1() == pitches[bells.charAt(place)-'1'], "wrong bell at "+index);
            require(msg.getCommand() == (on ? 0x90 : 0x80), "unpaired note");
            require(event.getTick() == (on ? tick : tick+90), "tick at "+index);
            if (!on) tick += 120;
            index++;
        }
        require(cues == 3, "missing warning");
        require(hasTempo && hasBells && hasEnd, "tempo/program/end");
        require(index == 2*6*(lines.size()-1) && lines.size()==38, "row count");
        System.out.printf("SMF 0 / 480 PPQ / 90 BPM / Tubular Bells / %d on-off pairs; all pitches and ticks match 37 rows. Cues single/bob/single at 7920, 17280, 26640 ticks.%n", index/2);
    }
}
