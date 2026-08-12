import traceback

try:
    import generate_synthetic_plates
    generate_synthetic_plates.setup_dirs()
    generate_synthetic_plates.create_dataset(500)
    generate_synthetic_plates.train()
    with open("synth_log.txt", "w") as f:
        f.write("SUCCESS")
except Exception as e:
    with open("synth_log.txt", "w") as f:
        f.write("ERROR:\n" + traceback.format_exc())
