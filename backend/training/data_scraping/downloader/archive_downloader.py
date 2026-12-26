import re
from internetarchive import download, Search, search_items, ArchiveSession,get_item
collections = ["americana", "newyorkpubliclibrary", ]
def find_collection_size(collection):
    s = ArchiveSession()
    query= f'mediatype:texts AND collection:{collection}'
    try:
        found = int(Search(s, query=query).num_found)
    except():
        return 0
    return(found)

def find_books_meta(collection, count, metas):
    s = ArchiveSession()
    query= f'mediatype:texts AND collection:{collection}'
    i = 0
    fields = ["identifier", "title", "imagecount","ocr", "creator", "format", "access-restricted-item", "private"];
    for result in Search(s, query=query,  params={"rows":count}, fields=fields):
        identifier = result.get("identifier")
        if(metas.get(identifier) != None):
            continue
        access_restricted = result.get("access-restricted-item")
        if(access_restricted == "true" or access_restricted == "True"):
            continue
        
        if((result.get("imagecount") == None or int(result["imagecount"]) < 30 or int(result["imagecount"]) > 400) or result.get('title') == None or result.get("creator") == None):
            continue
        fileformat = result.get("format",[]);
        pattern = r'text pdf'
        fileformat = [{
            "format":f
        } for f in fileformat if re.search(pattern,f, re.IGNORECASE)!=None]
        if(len(fileformat)== 0): continue
       
        metas[identifier] = {
            "title":result["title"],
            "creator":result["creator"],
            "imagecount":result["imagecount"],
            "ocr":True if result.get("ocr") != None else False,
            "files":fileformat
        }
        i+=1
    return metas
def download_from_identifier(identifier, dest):
    item = get_item(identifier=identifier)
    files = [f["name"] 
        for f in item.files
        if f["name"].lower().endswith("pdf")
    ]
    result = download(identifier=identifier, files=[files[0]], destdir=dest)

    

