# topsolid_mcp/helpers.py

from TopSolid.Kernel.Automating import TopSolidHost, PdmObjectType

def get_all_sub_documents(folder_id):
    documents = []

    folder_type, _ = TopSolidHost.Pdm.GetType(folder_id)
    if folder_type in (
        PdmObjectType.RecycleBinFolder,
        PdmObjectType.FavoritesFolder,
        PdmObjectType.TemplatesFolder,
        PdmObjectType.FavoritesDefaultFolder,
        PdmObjectType.TemplatesDefaultFolder,
    ):
        return documents

    folders, files = TopSolidHost.Pdm.GetConstituents(folder_id)
    documents.extend(files)

    for f in folders:
        documents.extend(get_all_sub_documents(f))

    return documents

def get_project_files(project_id):
    folders, files = TopSolidHost.Pdm.GetConstituents(project_id)
    all_files = list(files)

    for folder in folders:
        all_files.extend(get_all_sub_documents(folder))

    unique_docs = {}
    for f in all_files:
        obj_type, _ = TopSolidHost.Pdm.GetType(f)
        if obj_type == PdmObjectType.TopSolidDocument:
            unique_docs[f.Id] = f

    return list(unique_docs.values())
