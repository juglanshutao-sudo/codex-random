# P06 · 合唱分谱端到端独立评审

独立评审者 `/root/review_repro`，未参加项目实现。冻结代码 `02e79eae75d50e9683e0d69654f18bae025f3876`。在 Linux x86_64、CPython 3.12.14 上把冻结树单独复制到临时目录，从副本执行以下命令。判定仅适用于这个提交。

## 原创总谱和独立 SMF 解码

在 OpenJDK 21.0.13、CPython 3.12.14 执行下列前四项，均退出 0。运行新目录，第二次导出到已存在的 reviewed 退出 2，非法 --lane 88 退出 2 且没有创建输出目录。两类错误均带明确提示。十项项目测试通过。

```sh
python -B -m unittest discover -s tests -v
python -B choir.py export examples/rehearsal.musicxml reviewed
java research/CheckMidi.java reviewed/*.mid
diff -qr demo/first-entry reviewed
```

我另用报告末的 Java 程序从 MIDI 二进制读排练标记、音符、时长。三个文件均为 PPQ=480、止于 tick 4320（6.5 秒）。第二轨在 960 tick 首次发声，三轨均含起、A、B 三个标记，分别在 0、480、2400 tick。第一轨在 480 tick 同时发 D5/F5，F5 在 960 tick 结束，D5 在 1440 tick 结束。E5 的延音从 1440 到 2880 tick；同一音高在 2880 先关后开，保留了重新起音。

## Finale 官方乐谱互操作

下载文件的精确 URL 为 https://wpmedia.musicxml.com/wp-content/uploads/2021/06/ 加下列文件名。每份先 `python -B choir.py inspect FILE`，成功后另用 `python -B choir.py export FILE 新目录 --lane 1` 与 `java research/CheckMidi.java 新目录/*.mid` 验证声乐轨。[MakeMusic 示例集](https://www.musicxml.com/music-in-musicxml/example-set/)

| 乐谱与 SHA-256 | JDK 文件读回或错误 |
|---|---|
| Dichterliebe01.musicxml · 602068e968e796d343e03eaf9de083af455dcdd6668837fc54f85457e47c1224 | PPQ 480，25080 tick，82499980 µs，62 起音 |
| BrahWiMeSample.musicxml · 515c23413d01554f96d66ee3f7d491bbd1d8a1d091c4281a18f04fb7845ba61a | PPQ 480，24960 tick，32500000 µs，34 起音 |
| FaurReveSample.musicxml · 05d20b22e88a951eb197be74fd0fb4f729b77fedc72a372c4a2b7ed69d7cd12e | inspect 退出 2，P2 measure 3: chord lacks a preceding pitched note in its lane |

Fauré 的钢琴分部第 3 小节在同一记谱 voice=1 写 A（staff 2，起音）、C（staff 2，chord）、E/G（staff 1，chord），四个音应同时发生。两谱表的轨道身份仍可各自保留。一个合法的伴奏和弦就会阻断整个歌谱导出，包括仅需人声的情况。直接读源 XML 也能检查上述次序。把下面最小输入存为 cross.xml，执行 `python -B choir.py inspect cross.xml`，V1 在第 1 小节就报同样的错。建议把和弦起点独立于输出谱表身份记录，保留声部与相邻音的合法性约束。

```xml
<score-partwise version="4.0"><part-list><score-part id="P1"><part-name>Piano</part-name></score-part></part-list><part id="P1"><measure number="1" implicit="yes"><attributes><divisions>1</divisions><staves>2</staves></attributes><note><pitch><step>A</step><octave>4</octave></pitch><duration>1</duration><voice>1</voice><staff>2</staff></note><note><chord /><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><voice>1</voice><staff>2</staff></note><note><chord /><pitch><step>E</step><octave>4</octave></pitch><duration>1</duration><voice>1</voice><staff>1</staff></note><note><chord /><pitch><step>G</step><octave>4</octave></pitch><duration>1</duration><voice>1</voice><staff>1</staff></note></measure></part></score-partwise>
```

## PPQ 边界

下面的 fine.xml 只有一枚长 1/71 个四分拍的 C4。执行 `python -B choir.py inspect fine.xml` 返回 2，提示 Rhythm needs more precision than the supported SMF division。`smf.resolution` 从 480 累积最小公倍数，得到 34080，已经超出格式上限；实际最小精确 PPQ 为 71。以手工编码的同值 MIDI 实证：JDK 成功读回 `ppq=71 ticks=1 microseconds=7042 attacks=1`。因该限制，合法节奏会在 inspect 阶段被拒。建议仅在 480 兼容网格超上限时，回退到可精确表示全部事件时刻的合法 PPQ，并加真正无解的对照测试。

```xml
<score-partwise version="4.0"><part-list><score-part id="P1"><part-name>Piano</part-name></score-part></part-list><part id="P1"><measure number="1" implicit="yes"><attributes><divisions>71</divisions><staves>2</staves></attributes><note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><voice>1</voice><staff>1</staff></note></measure></part></score-partwise>
```

```sh
python -c "from pathlib import Path; Path('ppq71.mid').write_bytes(bytes.fromhex('4d546864000000060000000100474d54726b0000000c00903c5501803c0000ff2f00'))"
java research/CheckMidi.java ppq71.mid
```

判定：两份原创及两份外部谱上的导出与读回成功；第三份外部谱的跨谱表和弦及可表示节奏需要修正。V3 可按真实来源维护互操作样本，固定各轨的起音、总节拍、和弦的跨轨同步，以及可表示和不可表示两种节奏边界。

## 独立读回程序

保存为 DumpRepro.java，运行 `java DumpRepro.java reviewed/*.mid`。

```java
import java.io.File;
import javax.sound.midi.*;
class DumpRepro {
  public static void main(String[] paths) throws Exception {
    for (String p : paths) {
      Sequence q=MidiSystem.getSequence(new File(p));
      System.out.print(p+" ");
      for(Track t:q.getTracks()) for(int i=0;i<t.size();i++){
        MidiEvent e=t.get(i); MidiMessage m=e.getMessage();
        if(m instanceof ShortMessage n && (n.getCommand()==0x90 || n.getCommand()==0x80))
          System.out.print(e.getTick()+"/"+(n.getCommand()==0x90?"+":"-")+n.getData1()+" ");
        if(m instanceof MetaMessage mm && mm.getType()==6)
          System.out.print(e.getTick()+"/mark="+new String(mm.getData(),"UTF-8")+" ");
      }
      System.out.println("end="+q.getTickLength()+" durationUs="+q.getMicrosecondLength());
    }
  }
}

```
