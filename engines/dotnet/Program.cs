// Composer.cs -- third cross-runtime engine for docgen-profiler (reference only,
// not compiled/executed in the archive-build environment -- no .NET SDK present
// there. Mirrors py_composer.py and java/Composer.java's contract exactly:
// same CLI shape, same per-file status categories, same exit-code convention,
// so a Makefile target can treat all three interchangeably once you have the
// SDK installed locally.
//
// Build:  dotnet build engines/dotnet
// Run:    dotnet run --project engines/dotnet -- <templatesDir> <dataDir> <outDir>

using System.Xml;
using System.Xml.Xsl;

if (args.Length != 3)
{
    Console.Error.WriteLine("Usage: Composer <templatesDir> <dataDir> <outDir>");
    Environment.Exit(2);
}

string tplDir = args[0], dataDir = args[1], outDir = args[2];
Directory.CreateDirectory(outDir);

var templates = Directory.GetFiles(tplDir, "*.xsl").OrderBy(f => f).ToArray();
var reportLines = new List<string> { "id,status,error" };
int ok = 0, total = 0;

foreach (var tplPath in templates)
{
    total++;
    string stem = Path.GetFileNameWithoutExtension(tplPath);
    string recordPath = Path.Combine(dataDir, stem + ".xml");
    string outPath = Path.Combine(outDir, stem + ".xml");

    if (!File.Exists(recordPath))
    {
        reportLines.Add($"{stem},MISSING_RECORD,no matching record");
        continue;
    }

    try
    {
        var xslt = new XslCompiledTransform();
        xslt.Load(tplPath);
        using var writer = XmlWriter.Create(outPath, xslt.OutputSettings);
        xslt.Transform(recordPath, writer);
        reportLines.Add($"{stem},OK,");
        ok++;
    }
    catch (XsltException e)
    {
        reportLines.Add($"{stem},COMPILE_ERROR,{Sanitize(e.Message)}");
    }
    catch (Exception e)
    {
        reportLines.Add($"{stem},RUNTIME_ERROR,{Sanitize(e.Message)}");
    }
}

string reportPath = Path.Combine(outDir, "_compose_report_dotnet.csv");
File.WriteAllLines(reportPath, reportLines);

Console.WriteLine($"{ok}/{total} composed successfully (.NET engine)");
Console.WriteLine($"Report: {reportPath}");
Environment.Exit(ok == total ? 0 : 1);

static string Sanitize(string msg) => msg.Replace(",", ";").Replace("\n", " ").Replace("\r", "");
