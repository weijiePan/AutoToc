from .downloader.archive_downloader import download_from_identifier, find_books_meta,find_collection_size
import csv
from pathlib import Path
from os import path, cpu_count

from tqdm import tqdm
from ..tracker import write_down_download, read_csv_to_set, clear_csv
import multiprocessing 
import math
def start_download(source, max, download_folder):
    match(source):
        case "internetarchive":
            archive_download(max, download_folder)
    return None
def archive_download(max, download_folder):
    global pbar
    collections = { "newyorkpubliclibrary":0}
    metas = {}
    max_count = max
    for collection in collections:
        collections[collection] = find_collection_size(collection=collection)
        
        search_limit = min(max_count, collections[collection])
        print(f'search limit:{search_limit}')
        find_books_meta(collection, search_limit, metas)
    s = read_csv_to_set()
    removal_list = []
    for identifier in metas.keys():
        if identifier in s:
            removal_list.append(identifier)
    for identifier in removal_list:
        metas.pop(identifier)
        print(f'removed ${identifier}')
    pbar = tqdm(total = len(metas), desc = "Items to download")
    identifiers = list(metas.keys())
    identifier_groups = []
    group_len = int(len(identifiers)/cpu_count())
    if(group_len == 0 ): group_len = 1
    i = 0
    for i in range(0, len(identifiers), group_len):
        identifier_groups.append(identifiers[i: i+group_len])
    queue = multiprocessing.Queue()
    processes = []
    for group in identifier_groups:
        p = archive_download_process(group, download_folder, queue)
        p.start()
        processes.append(p)
    for _ in range(len(identifiers)):
        result = queue.get()
        if(result[0] == "failed"):
            print(f'failed downloading {result[1]}')
        else:
            write_down_download([result[1]], append=True)
        pbar.update(1)
    for p in processes:
        p.join()
    pbar.close()
    queue.close()
    queue.join_thread()

    return metas

class archive_download_process(multiprocessing.Process):
    def __init__(self, identifiers, download_folder, queue):
        super(archive_download_process, self).__init__()
        self.identifiers = identifiers
        self.download_folder = download_folder
        self.queue = queue
    def run(self):
        for identifier in self.identifiers:
            try:
                download_from_identifier(identifier, self.download_folder)
                self.queue.put(("success", identifier))
            except Exception as e:
                self.queue.put(("failed", identifier, str(e)))
        return len(self.identifiers)
        