# One-pass listening study

The discovery criterion is that at least three of five independent listeners recognize the opening motive in the final movement. Participant results collected for this edition currently total **zero**. The outcome is open.

## Prepare a neutral handout

From the project root, create a new folder for the recording and response form. The command copies the Opus stream losslessly while stripping descriptive tags and chapters.

```sh
mkdir listening-session
ffmpeg -nostdin -v error -i edition/porcelain-hours.opus -map 0:a:0 -map_metadata -1 -map_chapters -1 -c:a copy listening-session/Recording.opus
cp study/listener.txt listening-session/response.txt
```

Provide only those two files to each of five listeners who have not seen the score follower, cue table, piece description or another participant's response. Use anonymous codes L1–L5. Ask each listener to hear the whole recording once, then write an individual response before discussing the music. Record the words verbatim. Record any interruptions or prior exposure and repeat with an eligible listener if the session could not be completed.

## Code each completed response

The first phrase contains two low knocks followed by four pitched notes that leap up and then fall. In the final movement (2:48–4:04) the shape passes between instruments, then settles onto a single lower voice. The paired knocks return at 3:37. At 3:40 the same four-note contour begins lower and more slowly. A sustained fifth attack completes the reply at 3:49.

Count recognition if the listener places a return in the final movement (an approximate time or an unambiguous description of the quiet ending suffices) **and** identifies a relationship to the opening, such as the leap and descent, or a repeated pair of knocks followed by the same answer. Different pitch names, informal language and sung descriptions transcribed by the facilitator are acceptable. A generic change in volume or instrument count alone does not identify the motive. Keep ambiguous or absent evidence as an unrecognized return. Apply this rule before revealing the listening guide.

Retain each anonymous response, time or location, quoted recognition evidence, and counted yes/no. Report the numerator and all five completed responses. Until five valid responses are available, record the number completed and leave the criterion open. The score follower and the audio-path checks supply no human observations.
