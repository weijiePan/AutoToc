from os import path
import csv
training_folder = path.normpath(path.join(__file__,"../"))
training_assets_folder = path.normpath(path.join(training_folder, "../training_assets"))
tracker_csv = path.normpath(path.join(training_assets_folder, "tracker.csv"))
def clear_csv():
    with open(tracker_csv, "w") as csv_file:
        pass
def read_csv_to_set():
    with open(tracker_csv, "r") as csv_file:
        csv_list = list(csv.DictReader(csv_file))
        if(len(csv_list) == 0): return set()
    with open(tracker_csv, "r") as csv_file:
        csv_reader = csv.DictReader(csv_file)
        s = set()
        next(csv_reader)
        for row in csv_reader:
            s.add(row["identifier"])
        return s 
def write_down_download(identifiers=[], append=False):
    fields = ["identifier"]
    if(not append):
        with open(tracker_csv, "w") as csv_file:
            csv_writer = csv.writer(csv_file)
            csv_writer.writerow(fields)
            csv_writer.writerows([identifier] for identifier in identifiers)
    else:
        with open(tracker_csv, "a") as csv_file:
            s = read_csv_to_set()
            csv_writer = csv.writer(csv_file)
            if(len(s) == 0):
                csv_writer.writerow(fields)
            for row in identifiers:
                if row in s:
                    continue
                else:
                    csv_writer.writerow([row])
    


