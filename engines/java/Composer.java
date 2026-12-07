import javax.xml.transform.Transformer;
import javax.xml.transform.TransformerFactory;
import javax.xml.transform.stream.StreamResult;
import javax.xml.transform.stream.StreamSource;
import java.io.File;
import java.io.FileWriter;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * Composer.java -- cross-runtime comparison engine for docgen-profiler.
 *
 * Uses only the JDK's built-in javax.xml.transform (no external deps),
 * so it mirrors py_composer.py's output against a second, independent
 * XSLT implementation -- exactly the kind of cross-engine parity check
 * a real xPression-style composition layer needs after a version change.
 *
 * Build:  javac -d build Composer.java
 * Run:    java -cp build Composer <templatesDir> <dataDir> <outDir>
 *
 * Exit code: 0 if every template composed OK, 1 otherwise (same
 * convention as py_composer.py, so a Makefile can chain both and
 * treat either failure the same way).
 */
public class Composer {

    public static void main(String[] args) throws Exception {
        if (args.length != 3) {
            System.err.println("Usage: Composer <templatesDir> <dataDir> <outDir>");
            System.exit(2);
        }
        File tplDir = new File(args[0]);
        File dataDir = new File(args[1]);
        File outDir = new File(args[2]);
        outDir.mkdirs();

        File[] templates = tplDir.listFiles((d, name) -> name.endsWith(".xsl"));
        if (templates == null) templates = new File[0];
        Arrays.sort(templates);

        TransformerFactory factory = TransformerFactory.newInstance();
        List<String> report = new ArrayList<>();
        int ok = 0, total = 0;

        for (File tpl : templates) {
            total++;
            String stem = tpl.getName().substring(0, tpl.getName().length() - 4);
            File record = new File(dataDir, stem + ".xml");
            File out = new File(outDir, stem + ".xml");

            if (!record.exists()) {
                report.add(stem + ",MISSING_RECORD,no matching record");
                continue;
            }

            try {
                Transformer t = factory.newTransformer(new StreamSource(tpl));
                try (PrintWriter pw = new PrintWriter(new FileWriter(out))) {
                    t.transform(new StreamSource(record), new StreamResult(pw));
                }
                report.add(stem + ",OK,");
                ok++;
            } catch (javax.xml.transform.TransformerConfigurationException e) {
                report.add(stem + ",COMPILE_ERROR," + sanitize(e.getMessage()));
            } catch (Exception e) {
                report.add(stem + ",RUNTIME_ERROR," + sanitize(e.getMessage()));
            }
        }

        File reportFile = new File(outDir, "_compose_report_java.csv");
        try (PrintWriter pw = new PrintWriter(new FileWriter(reportFile))) {
            pw.println("id,status,error");
            for (String line : report) pw.println(line);
        }

        System.out.printf("%d/%d composed successfully (Java engine)%n", ok, total);
        System.out.println("Report: " + reportFile.getPath());
        System.exit(ok == total ? 0 : 1);
    }

    private static String sanitize(String msg) {
        if (msg == null) return "";
        return msg.replace(",", ";").replace("\n", " ").replace("\r", "");
    }
}
