import json
from smugmug_actions.auth import getRequestsHandler, getApiKey

def albumName(name, oga_no):
    if oga_no == '-':
        return name
    return f'{name} ({oga_no})'

def createAlbum(boat_name, oga_no):
    name = albumName(boat_name, oga_no)
    smugmug = getRequestsHandler()
    print(f'createAlbum {name}')
    r = smugmug.post(
        'https://www.smugmug.com/api/v2/folder/user/oga/Boats!albums',
        json.dumps({ 'UrlName': f'OGA-{oga_no}', 'Name': name }),
        headers={'Accept':'application/json', 'Content-Type': 'application/json'}
    )
    if r.status_code == 201:
        return {
            'statusCode': r.status_code,
            'headers': { 'Content-Type': 'application/json' },
            'body': { 'oga_no': oga_no, 'albumKey': r.json()['Response']['Album']['AlbumKey'] },
        }
    if r.status_code == 409:
        print(f'duplicate OGA no {oga_no}')
        album = r.json()['Conflicts']['/api/v2/folder/user/oga/Boats!albums']['Album']
        return {
            'statusCode': r.status_code,
            'headers': { 'Content-Type': 'application/json' },
            'body': { 'oga_no': oga_no, 'albumKey': album['AlbumKey'], 'name': album['Name'], 'urlName': album['UrlName'] },
        }
    return {
        'statusCode': r.status_code,
        'body': r.text
    }

def getAlbumKey(name, oga_no):
    searchText = albumName(name, oga_no)
    apiKey = getApiKey()
    smugmug = getRequestsHandler()
    r = smugmug.get(f'https://api.smugmug.com/api/v2/album!search',
        headers={'accept': 'application/json' },
        params={
            'APIKey': apiKey,
            'Scope': '/api/v2/user/oga',
            'SortDirection': 'Descending',
            'SortMethod': 'Rank',
            'Text': searchText,
        }
    )
    if r.ok:
        js = r.json()
        try:
            albums = js['Response']['Album']
            if len(albums)>0:
              albumKey = albums[0]['AlbumKey']
              return { 'statusCode': r.status_code, 'body': json.dumps({'albumKey': albumKey}) }
            return { 'statusCode': r.status_code, 'body': json.dumps(js) }
        except:
            print(f"no album for {searchText} response was {r.text}")
            return { 'statusCode': 404, 'body': json.dumps(r.text) }
    return { 'statusCode': r.status_code, 'body': json.dumps(r.text) }
