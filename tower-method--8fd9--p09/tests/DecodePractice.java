import javax.sound.midi.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/** Independent classroom fixture made with explicit adjacent pairs (ART SBS). */
class DecodePractice {
    static void check(boolean value, String reason) {
        if (!value) throw new AssertionError(reason);
    }

    static List<String> fixture() {
        char[] bells = "123456".toCharArray();
        List<String> rows = new ArrayList<>(List.of(new String(bells)));
        for (int r = 1; r <= 36; r++) {
            int[] left = r % 2 == 1 ? new int[]{0,2,4} : new int[]{1,3};
            if (r == 12 || r == 36) left = new int[]{4}; // single: 1234
            if (r == 24) left = new int[]{1,4};         // bob: 14
            for (int a : left) {
                char swap = bells[a];
                bells[a] = bells[a+1];
                bells[a+1] = swap;
            }
            rows.add(new String(bells));
        }
        return rows;
    }

    public static void main(String[] args) throws Exception {
        Path dir = Path.of(args[0]);
        char follow = args.length >= 2 ? args[1].charAt(0) : '6';
        boolean warnings = args.length < 3 || !args[2].equals("no-warning");
        List<String> rows = fixture();
        var tsv = Files.readAllLines(dir.resolve("practice.tsv"));
        check(tsv.size() == 38, "practice row count");
        for (int r=0; r<rows.size(); r++) {
            String row = rows.get(r);
            int place = row.indexOf(follow);
            String[] fields = tsv.get(r+1).split("\t", -1);
            check(fields[4].equals(String.valueOf(follow)) && fields[5].equals(String.valueOf(place+1)), "bell and place "+r);
            check(fields[7].equals(place == 0 ? "领头" : row.substring(place-1,place)), "predecessor "+r);
            check(fields[11].equals(row), "score permutation "+r);
            String movement = "起始";
            if (r > 0) movement = new String[]{"向前","留位","向后"}[place-rows.get(r-1).indexOf(follow)+1];
            check(fields[6].equals(movement), "movement "+r);
        }
        var seq = MidiSystem.getSequence(dir.resolve("practice.mid").toFile());
        check(seq.getResolution()==480 && seq.getTracks().length==1, "SMF timebase");
        Track track = seq.getTracks()[0];
        int bells = 0, markers = 0, clicks = 0;
        int[] pitch = {57,55,53,52,50,48};
        long[] warns = {7920,17280,26640};
        String[] words = {"single","bob","single"};
        boolean focusProgram = false;
        for (int i = 0; i < track.size(); i++) {
            MidiEvent ev = track.get(i);
            if (ev.getMessage() instanceof MetaMessage meta) {
                if (meta.getType()==7) {
                    check(warnings && markers < 3 && warns[markers]==ev.getTick(), "text cue tick");
                    check(words[markers++].equals(new String(meta.getData(),StandardCharsets.UTF_8)), "text cue");
                }
                continue;
            }
            ShortMessage msg = (ShortMessage)ev.getMessage();
            int channel = msg.getChannel();
            if (msg.getCommand()==ShortMessage.PROGRAM_CHANGE) {
                if (channel==1 && msg.getData1()==9) focusProgram = true;
                continue;
            }
            if (channel == 9) {
                boolean on = clicks%2==0;
                check(warnings && clicks<6 && ev.getTick()==warns[clicks/2]+(on?0:90), "audible cue tick");
                check(msg.getData1()==76 && msg.getCommand()==(on?144:128) && msg.getData2()==(on?89:0), "wood block");
                clicks++;
                continue;
            }
            int r=bells/12, p=(bells/2)%6;
            boolean on=bells%2==0;
            char bell=rows.get(r).charAt(p);
            boolean focus=bell==follow;
            check(ev.getTick()==120L*(6*r+(r+1)/2+p)+(on?0:90), "strike tick");
            check(channel==(focus?1:0) && msg.getData1()==pitch[bell-'1'], "strike pitch");
            check(msg.getCommand()==(on?144:128) && msg.getData2()==(on?(focus?106:52):0), "strike dynamics");
            bells++;
        }
        check(focusProgram && bells==444 && markers==(warnings?3:0) && clicks==2*markers,"totals");
        System.out.printf("Bell %s: 37 personal positions, movements and predecessors; 222 pitch/time/velocity pairs; %d audible and text cues verified.%n", follow, markers);
    }
}
