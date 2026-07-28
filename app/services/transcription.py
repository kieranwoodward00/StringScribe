from basic_pitch.inference import predict
import music21
import librosa
import pretty_midi


def process_audio_to_xml(audio_path, instrument):
    print("Running AI pitch detection...")

    model_output, midi_data, note_events = predict(audio_path)

    return None