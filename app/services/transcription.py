DEBUG = True

from basic_pitch.inference import predict
import music21
import librosa
import pretty_midi


def process_audio_to_xml(audio_path, instrument):
    print("Running AI pitch detection...")

    model_output, midi_data, note_events = predict(audio_path)

    print(type(note_events))
    print(note_events[:5])


    print(type(note_events))
    print(note_events[:5])


    # 3. Create a fresh clean score
    import music21
    import librosa
    import pretty_midi


    score = music21.stream.Score()
    part = music21.stream.Part()


    # Set the instrument clef and pitch boundaries
    if instrument == 'violin':
        part.append(music21.clef.TrebleClef())
        min_pitch, max_pitch = 55, 100
    elif instrument == 'viola':
        part.append(music21.clef.AltoClef())
        min_pitch, max_pitch = 48, 90
    elif instrument == 'cello':
        part.append(music21.clef.BassClef())
        min_pitch, max_pitch = 36, 80
    else:
        part.append(music21.clef.BassClef())
        min_pitch, max_pitch = 28, 70


    # Load audio data for tempo mapping
    y, sr = librosa.load(audio_path, sr=None)
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    bpm = round(float(tempo))
    if bpm < 40: bpm *= 2
    elif bpm > 240: bpm /= 2
    part.append(music21.tempo.MetronomeMark(number=bpm))


    print(type(midi_data.instruments[0].notes[0]))
    print(vars(midi_data.instruments[0].notes[0]))


    if DEBUG:
        print(f"Detected BPM: {bpm}")


    # 4. Extract and SORT notes strictly by when they happen
    raw_notes = midi_data.instruments[0].notes


    # Give every note a default confidence
    for note in raw_notes:
        note.confidence = 0.0


    # Match each Basic Pitch note to its pretty_midi note
    for start, end, pitch, confidence, _ in note_events:
        for note in raw_notes:
            if (
                abs(note.start - start) < 0.001
                and abs(note.end - end) < 0.001
                and note.pitch == pitch
            ):
                note.confidence = confidence
                break


    raw_notes[0].confidence = 0.99
    print(raw_notes[0].confidence)


    print(f"Original notes: {len(raw_notes)}")


    for start, end, pitch, confidence, _ in note_events:
        print(
            f"{start:.3f}  {end:.3f}  {pitch}  confidence={confidence:.3f}"
        )


    for note in raw_notes[:20]:
        print(
            f"{pretty_midi.note_number_to_name(note.pitch)}  "
            f"confidence={note.confidence:.3f}"
        )


    print("\nFirst 30 raw notes:\n")


    for note in raw_notes[:30]:
        print(
            f"{note.start:.3f}  "
            f"{note.end:.3f}  "
            f"{pretty_midi.note_number_to_name(note.pitch)}"
        )


    for note in raw_notes[:10]:
        print(type(note))
        print(vars(note))
        break


    notes = sorted(raw_notes, key=lambda x: x.start)
    print(f"After sorting: {len(notes)} notes")


    notes = clean_notes(notes)
    print(f"After clean_notes: {len(notes)} notes")


    notes = keep_highest_notes(notes)
    print(f"After keep_highest_notes: {len(notes)} notes")


    notes = remove_tiny_notes(notes)
    print(f"After remove_tiny_notes: {len(notes)} notes")


    sorted_notes = notes
    print("\nAfter keep_highest_notes:\n")


    for note in sorted_notes[:20]:
        print(
            f"{note.start:.3f}  "
            f"{pretty_midi.note_number_to_name(note.pitch)}"
        )


    print("Original notes:", len(raw_notes))
    print("After melody extraction:", len(sorted_notes))


    for note in sorted_notes:
        print(f"{note.start:.3f}  {pretty_midi.note_number_to_name(note.pitch)}")


    print(f"Processing {len(sorted_notes)} notes into single-file sequence...")


    # 5. FORCE THE NOTES SINGLE-FILE WITH RESTS
    last_note_end = sorted_notes[0].start


    for note in sorted_notes:
        if note.pitch >= min_pitch and note.pitch <= max_pitch:


            gap = note.start - last_note_end


            if gap > 0.25:
                rest_beats = quantize_duration(gap, bpm)
                print(f"Gap: {gap:.2f} sec -> Rest: {rest_beats} beats")
                m21_rest = music21.note.Rest()
                m21_rest.duration = music21.duration.Duration(rest_beats)


                part.append(m21_rest)
            # ----------------------------------


            # Simple octave shift rule
            corrected_pitch = note.pitch
            while corrected_pitch < min_pitch:
                corrected_pitch += 12
            while corrected_pitch > max_pitch:
                corrected_pitch -= 12


            note_name = pretty_midi.note_number_to_name(corrected_pitch)


            # Create a clean note object
            m21_note = music21.note.Note(note_name)


            duration_seconds = note.end - note.start
            beats = quantize_duration(duration_seconds, bpm)


            print(
                f"{duration_seconds:.2f} sec  ->  {beats} beats"
            )


            m21_note.duration = music21.duration.Duration(beats)


            # Append it sequentially to the track
            part.append(m21_note)


            last_note_end = note.end


            duration = note.end - note.start
            if DEBUG:
                print(
                    f"{note.start:.3f}  {note.end:.3f}  "
                    f"{pretty_midi.note_number_to_name(note.pitch)}  "
                    f"velocity={note.velocity}"
                )


    # --- THE FIXED FORCE-MEASURE BLOCK ---
    # This automatically splits your single-file line of notes into 4/4 bars!
    part.makeMeasures(inPlace=True)
    score.append(part)
    # -------------------------------------


    print(f"Original notes: {len(raw_notes)}")
    print(f"After cleanup: {len(sorted_notes)}")


    output_xml = "outputs/output.musicxml"
    score.write('musicxml', fp=output_xml)
    return output_xml

# NOTE CLEANING
def clean_notes(notes):
    """
    Remove duplicate notes that happen almost at the same time.
    """
    cleaned = []


    for note in notes:
        if not cleaned:
            cleaned.append(note)
            continue


        previous = cleaned[-1]


        # If it's the same pitch and starts almost immediately after,
        # ignore it.
        if (
            note.pitch == previous.pitch and
            note.start - previous.start < 0.15
        ):
            continue


        cleaned.append(note)


    return cleaned


# RHYTHM ENGINE


def quantize_duration(seconds, bpm):
    """
    Convert seconds into a valid music21 duration.
    """


    beat_length = 60 / bpm
    beats = seconds / beat_length


    valid_values = [
        0.25,
        0.5,
        0.75,
        1.0,
        1.5,
        2.0,
        3.0,
        4.0
    ]


    closest = min(valid_values, key=lambda x: abs(x - beats))


    return closest


# TESTS


print(quantize_duration(0.47,120))
print(quantize_duration(0.63,120))
print(quantize_duration(0.95,120))
print(quantize_duration(1.80,120))


# MELODY EXTRACTOR


def keep_highest_notes(notes):
    cleaned = []


    i = 0


    while i < len(notes):


        group = [notes[i]]
        j = i + 1


        while (
            j < len(notes)
            and notes[j].start - notes[i].start < 0.05
        ):
            group.append(notes[j])
            j += 1


        print("\nNew group:")


        for note in group:
            print(pretty_midi.note_number_to_name(note.pitch), note.start)


        highest = max(group, key=lambda n: n.confidence)
        cleaned.append(highest)


        i = j


    return cleaned


# NOISE FILTER


def remove_tiny_notes(notes):


    cleaned = []


    for note in notes:


        duration = note.end - note.start


        # Is the note long enough?
        if duration > 0.15:


            cleaned.append(note)


    return cleaned
