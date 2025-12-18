
from datetime import datetime
import sys, os
import clr
import asyncio

import System

from fastmcp import FastMCP, Client
from fastapi.responses import JSONResponse
from System import String, Double
from System.Collections.Generic import List

# Initialise MCP
mcp = FastMCP("TopSolid MCP Server")

# Chemin vers le dossier contenant la DLL TopSolid
topsolid_path = r"C:\Program Files\TOPSOLID\TopSolid 7.19\bin"

if not os.path.exists(topsolid_path):
    raise FileNotFoundError(f"Le chemin {topsolid_path} nexiste pas")

sys.path.append(topsolid_path)

print(clr.__version__)

try:
    clr.AddReference("TopSolid.Kernel.Automating")
    print("DLL TopSolid.Kernel.Automating loaded successfully")
    clr.AddReference("TopSolid.Cad.Design.Automating")
    print("DLL TopSolid.Cad.Design.Automating loaded successfully")
except Exception as e:
    print(f"Erreur chargement DLL : {e}")
    exit(1)

from TopSolid.Kernel.Automating import TopSolidHost, IDocuments, IApplication, DocumentId, IPdm, PdmObjectId, PdmMajorRevisionId, PdmMinorRevisionId, IElements, ElementId, ISketches2D, SmartPlane3D, SmartPoint3D, SmartDirection3D, IGeometries3D, Point2D, ElementItemId, IShapes, SmartSection3D, SmartReal, UnitType, ParameterType, PdmObjectType
from TopSolid.Cad.Design.Automating import TopSolidDesignHost


def helper_g_a_s_d(folder_id, includes_family_instances=False):
    """
    Gets all sub documents of a folder.

    :param folder_id: The folder identifier (PdmObjectId)
    :param includes_family_instances: Whether to include family instances
    :return: list of PdmObjectId
    """
    all_documents = []

    # Récupérer le type du dossier
    folder_type,extension = TopSolidHost.Pdm.GetType(folder_id)

    # Vérifier que le dossier n'est pas un dossier spécial
    if folder_type not in (
        PdmObjectType.RecycleBinFolder,
        PdmObjectType.FavoritesFolder,
        PdmObjectType.TemplatesFolder,
        PdmObjectType.FavoritesDefaultFolder,
        PdmObjectType.TemplatesDefaultFolder
    ):
        # Récupérer tous les dossiers et documents de premier niveau
        out_folders_list, out_document_list = TopSolidHost.Pdm.GetConstituents(folder_id)

        # Ajouter les documents
        all_documents.extend(out_document_list)

        # Appel récursif sur les sous-dossiers
        for object_id in out_folders_list:
            all_documents.extend(
                helper_g_a_s_d(object_id, includes_family_instances)
            )

    return all_documents

def helper_g_p_f(current_project):
    """
    Gets all project files (unique TopSolid documents) from a project folder.

    :param current_project: PdmObjectId of the current project
    :return: list of PdmObjectId
    """
    files_to_export = []

    # Récupère les dossiers et fichiers de premier niveau
    folders, files =TopSolidHost.Pdm.GetConstituents(current_project)

    # Commence avec les fichiers de premier niveau
    files_to_export_all = list(files)

    # Parcourt les sous-dossiers
    for folder in folders:
        folder_type, extension = TopSolidHost.Pdm.GetType(folder)
        if folder_type not in (
            PdmObjectType.RecycleBinFolder,
            PdmObjectType.FavoritesFolder,
            PdmObjectType.TemplatesFolder,
            PdmObjectType.FavoritesDefaultFolder,
            PdmObjectType.TemplatesDefaultFolder
        ):
            files_to_export_all.extend(helper_g_a_s_d(folder))

    # Garde uniquement les documents TopSolid, et enlève les doublons sur .Id
    unique_docs = {}
    for p in files_to_export_all:
        obj_type, _ = TopSolidHost.Pdm.GetType(p)
        if obj_type == PdmObjectType.TopSolidDocument:
            unique_docs[p.Id] = p  # remplace les doublons par la première occurrence

    # Ajoute dans la liste finale
    files_to_export.extend(unique_docs.values())

    return files_to_export

@mcp.tool
def get_topsolid_version(start_if_not_running: bool = True, timeout_ms: int = 5000) -> str:
    """
    Connection to TopSolid and return TopSolid version.
    """
    try:
        connected = TopSolidHost.Connect(start_if_not_running, timeout_ms)
        if TopSolidHost.IsConnected:
            version = TopSolidHost.Application.Version
            return f"Version is {version}"
            # return {"status": "success", "message": version}
        else:
            return "Fail to connect to TopSolid"
            # return {"status": "error", "message": "Fail to connect to TopSolid"}
    except Exception as e:
        return str(e)

# client = Client(mcp)

# async def getTopSolidVersion(start_if_not_running: bool, timeout_ms: int ):
#     async with client:
#         result = await client.call_tool("get_topsolid_version", {"start_if_not_running": start_if_not_running, "timeout_ms": timeout_ms })
#         print(result)

# asyncio.run(getTopSolidVersion(True,5000))


@mcp.tool
def get_edited_document() -> str:
    """
    Gets current document
    """
    try:
        connected = TopSolidHost.Connect(True, 5000)
        if TopSolidHost.IsConnected:
            if TopSolidHost.Documents.EditedDocument.IsEmpty:
                return "No document opened"
            else:
                return str(TopSolidHost.Documents.EditedDocument.PdmDocumentId)
        else:
            return "TopSolid not connected"
    except Exception as e:
        return str(e)

# client = Client(mcp)

# async def getEditedDocument():
#     async with client:
#         result = await client.call_tool("get_edited_document", {})
#         print(result)

# asyncio.run(getEditedDocument())

@mcp.tool
def rename_document(newName: str) -> str:
    """
    Renames the edited document
    """
    try:
        connected = TopSolidHost.Connect(True, 5000)
        if TopSolidHost.IsConnected:
            if TopSolidHost.Documents.EditedDocument.IsEmpty:
                return "No document opened"
            else:
                try:                             
                    partDocumentId=TopSolidHost.Documents.EditedDocument                                     
                    if TopSolidHost.Application.StartModification("Rename current document", False):
                        TopSolidHost.Documents.EnsureIsDirty(partDocumentId)                        
                        partDocumentId=TopSolidHost.Documents.EditedDocument
                        TopSolidHost.Documents.SetName(partDocumentId, newName);                        
                        TopSolidHost.Application.EndModification(True, True);
                    else:
                        return "Unable to perform modifications"
                except Exception as e:
                    TopSolidHost.Application.EndModification(False, False);
                    return str(e)
                TopSolidHost.Documents.Save(partDocumentId);
                return "Document renaming done"
        else:
            return "TopSolid not connected"          
        
    except Exception as e:
        return str(e)

# client = Client(mcp)

# async def renameDocument(myNewName: str):
#     async with client:
#         result = await client.call_tool("rename_document", {"newName": myNewName})
#         print(result)

# asyncio.run(renameDocument("thisIsATest"))

@mcp.tool
def create_rectangular_sketch(length: int, width: int) -> str:
    """
    Creates a rectangular sketch
    """
    try:
        connected = TopSolidHost.Connect(True, 5000)
        if TopSolidHost.IsConnected:
            if TopSolidHost.Documents.EditedDocument.IsEmpty:
                return "No document opened"
            else:
                try:                             
                    partDocumentId=TopSolidHost.Documents.EditedDocument                                     
                    if TopSolidHost.Application.StartModification("Creates a rectangular sketch", False):
                        TopSolidHost.Documents.EnsureIsDirty(partDocumentId)                        
                        partDocumentId=TopSolidHost.Documents.EditedDocument
                        smartplaneXY=SmartPlane3D(TopSolidHost.Geometries3D.GetAbsoluteXYPlane(partDocumentId), False)
                        smartPoint=SmartPoint3D(TopSolidHost.Geometries3D.GetAbsoluteOriginPoint(partDocumentId))
                        smartDirection=SmartDirection3D(TopSolidHost.Geometries3D.GetAbsoluteYAxis(partDocumentId),False)
                        sketchId = TopSolidHost.Sketches2D.CreateSketchIn3D(partDocumentId, smartplaneXY,smartPoint,False,smartDirection)
                        TopSolidHost.Elements.SetName(sketchId, f"RectSketch_{length}x{width}")
                        TopSolidHost.Sketches2D.StartModification(sketchId)
                        pt1 = Point2D(0, 0)
                        pt2 = Point2D(0, Double(length/1000))
                        pt3 = Point2D(Double(width/1000), Double(length/1000))
                        pt4 = Point2D(Double(width/1000), 0)

                        vertexPt1 = TopSolidHost.Sketches2D.CreateVertex(pt1)
                        vertexPt2 = TopSolidHost.Sketches2D.CreateVertex(pt2)
                        vertexPt3 = TopSolidHost.Sketches2D.CreateVertex(pt3)
                        vertexPt4 = TopSolidHost.Sketches2D.CreateVertex(pt4)
                        segment1 = TopSolidHost.Sketches2D.CreateLineSegment(vertexPt1, vertexPt2)
                        segment2 = TopSolidHost.Sketches2D.CreateLineSegment(vertexPt2, vertexPt3)
                        segment3 = TopSolidHost.Sketches2D.CreateLineSegment(vertexPt3, vertexPt4)
                        segment4 = TopSolidHost.Sketches2D.CreateLineSegment(vertexPt4, vertexPt1)
                        listOfSegments = List[ElementItemId]()
                        for segment in [segment1, segment2, segment3, segment4]:
                            listOfSegments.Add(segment)
                        TopSolidHost.Sketches2D.CreateProfile(listOfSegments);
                        TopSolidHost.Sketches2D.EndModification();

                        TopSolidHost.Application.EndModification(True, True);
                    else:
                        return "Unable to perform modifications"
                except Exception as e:
                    TopSolidHost.Application.EndModification(False, False);
                    return str(e)
                TopSolidHost.Documents.Save(partDocumentId);
                return "Sketch creation done"
        else:
            return "TopSolid not connected"        
    except Exception as e:
        return str(e)

# client = Client(mcp)

# async def createRectangularSketch(length: int, width: int):
#     async with client:
#         result = await client.call_tool("creates_rectangular_sketch", {"length": length, "width": width})
#         print(result)

# asyncio.run(createRectangularSketch(400,800))

@mcp.tool
def create_rectangular_block(length:int, width:int, height: int)->str:
    """
    Creates a rectangular block
    """
    try:
        connected = TopSolidHost.Connect(True, 5000)
        if TopSolidHost.IsConnected:
            if TopSolidHost.Documents.EditedDocument.IsEmpty:
                return "No document opened"
            else:
                try:                             
                    partDocumentId=TopSolidHost.Documents.EditedDocument                                     
                    if TopSolidHost.Application.StartModification("Creates a rectangular block", False):
                        TopSolidHost.Documents.EnsureIsDirty(partDocumentId)                        
                        partDocumentId=TopSolidHost.Documents.EditedDocument
                        smartplaneXY=SmartPlane3D(TopSolidHost.Geometries3D.GetAbsoluteXYPlane(partDocumentId), False)
                        smartPoint=SmartPoint3D(TopSolidHost.Geometries3D.GetAbsoluteOriginPoint(partDocumentId))
                        smartDirection=SmartDirection3D(TopSolidHost.Geometries3D.GetAbsoluteYAxis(partDocumentId),False)
                        sketchId = TopSolidHost.Sketches2D.CreateSketchIn3D(partDocumentId, smartplaneXY,smartPoint,False,smartDirection)
                        date=datetime.now()
                        TopSolidHost.Elements.SetName(sketchId, f"RectSketchForBlock_{date}-{length}x{width}")
                        TopSolidHost.Sketches2D.StartModification(sketchId)
                        pt1 = Point2D(0, 0)
                        pt2 = Point2D(0, Double(length/1000))
                        pt3 = Point2D(Double(width/1000), Double(length/1000))
                        pt4 = Point2D(Double(width/1000), 0)

                        vertexPt1 = TopSolidHost.Sketches2D.CreateVertex(pt1)
                        vertexPt2 = TopSolidHost.Sketches2D.CreateVertex(pt2)
                        vertexPt3 = TopSolidHost.Sketches2D.CreateVertex(pt3)
                        vertexPt4 = TopSolidHost.Sketches2D.CreateVertex(pt4)
                        segment1 = TopSolidHost.Sketches2D.CreateLineSegment(vertexPt1, vertexPt2)
                        segment2 = TopSolidHost.Sketches2D.CreateLineSegment(vertexPt2, vertexPt3)
                        segment3 = TopSolidHost.Sketches2D.CreateLineSegment(vertexPt3, vertexPt4)
                        segment4 = TopSolidHost.Sketches2D.CreateLineSegment(vertexPt4, vertexPt1)
                        listOfSegments = List[ElementItemId]()
                        for segment in [segment1, segment2, segment3, segment4]:
                            listOfSegments.Add(segment)
                        TopSolidHost.Sketches2D.CreateProfile(listOfSegments);
                        TopSolidHost.Sketches2D.EndModification();

                        smartSection3d=SmartSection3D(sketchId)
                        smartSection3dZ=SmartDirection3D.DZ
                        smartHeight=SmartReal(UnitType.Length, Double(height/1000))
                        smartAngle=SmartReal(UnitType.Angle, 0)

                        TopSolidHost.Shapes.CreateExtrudedShape(partDocumentId, smartSection3d, smartSection3dZ, smartHeight, smartAngle, False, False);

                        TopSolidHost.Application.EndModification(True, True);
                    else:
                        return "Unable to perform modifications"
                except Exception as e:
                    TopSolidHost.Application.EndModification(False, False);
                    return str(e)
                TopSolidHost.Documents.Save(partDocumentId);
                return "Block creation done"
        else:
            return "TopSolid not connected"        
    except Exception as e:
        return str(e)

# client = Client(mcp)

# async def createRectangularBlock(length: int, width: int, height:int):
#     async with client:
#         result = await client.call_tool("create_rectangular_block", {"length": length, "width": width, "height": height})
#         print(result)

# asyncio.run(createRectangularBlock(400,800,500))

# functions to add
# fetch documents by name, by name and type
# fetch document properties
# modify one document property

@mcp.tool 
def set_parameter_value(documentId:str, parameterName:str, parameterValue:object)->str:
    """
    Sets value for a parameter of a document
    """
    try:
        connected = TopSolidHost.Connect(True, 5000)
        if TopSolidHost.IsConnected:
            pdmObject=PdmObjectId(documentId)
            if pdmObject.IsEmpty:
                return "Object not found"
            try:  
                if TopSolidHost.Application.StartModification("Set Parameter Value", False):
                    currentDocument=TopSolidHost.Documents.GetDocument(pdmObject)
                    TopSolidHost.Documents.EnsureIsDirty(currentDocument) 
                    currentDocument=TopSolidHost.Documents.GetDocument(pdmObject)
                    parameter = TopSolidHost.Elements.SearchByName(currentDocument,parameterName)
                    if parameter.IsEmpty:
                        TopSolidHost.Application.EndModification(False, False);
                        return "Parameter not found"
                    else:                       
                        parameterType=TopSolidHost.Parameters.GetParameterType(parameter)
                        match parameterType:
                            case ParameterType.Text:
                                TopSolidHost.Parameters.SetTextValue(parameter,str(parameterValue))
                            case ParameterType.Boolean:
                                TopSolidHost.Parameters.SetBooleanValue(parameter,bool(parameterValue))
                        TopSolidHost.Application.EndModification(True, True);
                else:
                    return "Unable to perform modifications"
            except Exception as e:
                TopSolidHost.Application.EndModification(False, False);
                return str(e)
            TopSolidHost.Documents.Save(currentDocument);
            return "Parameter modified!"
        else:
            return "TopSolid not connected"        
    except Exception as e:
        return str(e)

# client = Client(mcp)

# async def setParameterValue(pdmObjectId:str, parameterName:str, parameterValue:object):
#     async with client:
#         result = await client.call_tool("set_parameter_value", {"pdmObjectId": pdmObjectId, "parameterName": parameterName, "parameterValue": parameterValue})
#         print(result)

# asyncio.run(setParameterValue("19_utsmrgkllhuupodmlqyxpzvrje&7e7","$TopSolid.Kernel.TX.Properties.Author","TopSolidMCP"))

@mcp.tool
def getTopSolidCurrentProjectId()->str:
    """
    Gets current project Id
    """
    try:
        connected = TopSolidHost.Connect(True, 5000)
        if TopSolidHost.IsConnected:
            projectId=TopSolidHost.Pdm.GetCurrentProject()
            return str(projectId.Id)
        else:
            return "TopSolid not connected"        
    except Exception as e:
        return str(e)


@mcp.tool
def getDocuments(projectId:str)-> list[str]:
    """
    Gets documents from a project
    """
    try:
        connected = TopSolidHost.Connect(True, 5000)
        if TopSolidHost.IsConnected:
            projectPdmId=PdmObjectId(projectId)
            if projectPdmId.IsEmpty:
                return "Unknow project" 
            else:
                files=helper_g_p_f(projectPdmId)
                return [str(f.Id) for f in files]
        else:
            return "TopSolid not connected"        
    except Exception as e:
        return [f"Error: {e}"]


@mcp.tool
def filterDocumentListByExtension(documentsList:list[str],extension:str)-> list[str]:
    """
    Filter documents by extension with . character first
    """
    try:
        connected = TopSolidHost.Connect(True, 5000)
        if TopSolidHost.IsConnected:
            filteredList: list[str] = []
            for f in documentsList:
                filePdmId=PdmObjectId(f)
                if filePdmId.IsEmpty:
                    continue
                else:
                    pdmObjectIdTypeReturned, extensionFound=TopSolidHost.Pdm.GetType(filePdmId)
                    if extensionFound == extension:
                        filteredList.append(f)
            return filteredList
        else:
            return []        
    except Exception as e:
        return [f"Error: {e}"]

@mcp.tool
def updateDocuments(documentsList:list[str],updateAll: bool)-> list[str]:
    """
    Update documents, choose whether to update all
    """
    try:
        connected = TopSolidHost.Connect(True, 5000)
        if TopSolidHost.IsConnected:
            documentsUpdated: list[str] = []
            for f in documentsList:
                filePdmId=PdmObjectId(f)
                if filePdmId.IsEmpty:
                    continue
                else:
                    try:      
                        documentId=TopSolidHost.Documents.GetDocument(filePdmId)
                        TopSolidHost.Application.StartModification("Update document", False)
                        TopSolidHost.Documents.EnsureIsDirty(documentId)         
                        documentId=TopSolidHost.Documents.GetDocument(filePdmId)
                        TopSolidHost.Documents.Update(documentId,updateAll)
                        TopSolidHost.Application.EndModification(True, True);
                        documentsUpdated.append(f)
                    except Exception as e:
                        TopSolidHost.Application.EndModification(False, False);
            return documentsUpdated
        else:
            return []        
    except Exception as e:
        return [f"Error: {e}"]

@mcp.tool
def saveDocuments(documentsList:list[str],recursive: bool)-> list[str]:
    """
    Save documents, can be recursive
    """
    try:
        connected = TopSolidHost.Connect(True, 5000)
        if TopSolidHost.IsConnected:
            documentsUpdated: list[str] = []
            for f in documentsList:
                filePdmId=PdmObjectId(f)
                if filePdmId.IsEmpty:
                    continue
                else:
                    TopSolidHost.Pdm.Save(filePdmId,recursive)
                    documentsUpdated.append(f)
            return documentsUpdated
        else:
            return []        
    except Exception as e:
        return [f"Error: {e}"]

@mcp.tool
def checkInDocuments(documentsList:list[str],recursive: bool)-> list[str]:
    """
    Check in documents, can be recursive
    """
    try:
        connected = TopSolidHost.Connect(True, 5000)
        if TopSolidHost.IsConnected:
            documentsToCheckIn: list[PdmObjectId] = []
            for f in documentsList:
                filePdmId=PdmObjectId(f)
                if filePdmId.IsEmpty:
                    continue
                else:
                    documentsToCheckIn.append(filePdmId)
            if not documentsToCheckIn:
                return []            
            documentsToCheckInTopSolid = List[PdmObjectId]()
            for doc in documentsToCheckIn:
                documentsToCheckInTopSolid.Add(doc)
            TopSolidHost.Pdm.CheckInSeveral(documentsToCheckInTopSolid, recursive)
            return [str(d.Id) for d in documentsToCheckIn]
        else:
            return []        
    except Exception as e:
        return [f"Error: {e}"]

# client = Client(mcp)

# async def getfiltereddocumentbytypethensetauthor(extension:str):
#     async with client:
#         resultList: list[str] = []
#         project_id = await client.call_tool("getTopSolidCurrentProjectId")    
#         # print(project_id)
#         documents  = await client.call_tool("getDocuments",{"projectId": project_id.data}) 
#         # print(documents)
#         documentsFiltered=await client.call_tool("filterDocumentListByExtension",{"documentsList": documents.data, "extension": extension})    
#         # print(documentsFiltered)
#         for doc in documentsFiltered.data:
#             await client.call_tool("set_parameter_value",{"documentId":doc,"parameterName": "$TopSolid.Kernel.TX.Properties.Author","parameterValue":"Admin"})
#             resultList.append(doc)
#         # print(resultList)
#         updatedDocs = await client.call_tool("updateDocuments",{"documentsList": documents.data, "updateAll": True})  
#         saved =await client.call_tool("saveDocuments",{"documentsList": documents.data, "recursive": True})  
#         documentsCheckedIn=await client.call_tool("checkInDocuments",{"documentsList": documents.data, "recursive": False})
#         print(documentsCheckedIn)

# asyncio.run(getfiltereddocumentbytypethensetauthor(".TopPrt"))


    



if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=5000)

