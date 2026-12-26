from .downloader.archive_downloader import download_from_identifier, find_books_meta,find_collection_size
import csv
from pathlib import Path
from os import path
from tqdm import tqdm
from ..tracker import write_down_download, read_csv_to_set, clear_csv
import multiprocessing 
def start_download(source, max, download_folder):
    match(source):
        case "internetarchive":
            archive_download(max, download_folder)
    return None
def archive_download(max, download_folder):

    collections = { "newyorkpubliclibrary":0}
    metas = {}
    max_count = max
    for collection in collections:
        collections[collection] = find_collection_size(collection=collection)
        search_limit = min(max_count, collections[collection])
        find_books_meta(collection, search_limit, metas)
    s = read_csv_to_set()
    removal_list = []
    for identifier in metas.keys():
        if identifier in s:
            removal_list.append(identifier)
    for identifier in removal_list:
        metas.pop(identifier)
        print(f'removed ${identifier}')
    write_down_download(list(metas.keys()), append=True)
    pbar = tqdm(total = len(metas), desc = "Items to download")
    for identifier, meta in metas.items():
        download_from_identifier(identifier, download_folder)
        pbar.update(1)
    return metas

class archive_download_process()