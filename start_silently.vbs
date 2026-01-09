Set fso = CreateObject("Scripting.FileSystemObject")
currentDir = fso.GetParentFolderName(WScript.ScriptFullName)
launcherPath = fso.BuildPath(currentDir, "launcher.bat")

Set WinScriptHost = CreateObject("WScript.Shell")
WinScriptHost.Run Chr(34) & launcherPath & Chr(34), 0
Set WinScriptHost = Nothing
