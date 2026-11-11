// Headless helper.
//  args: "syms:<regex>"   -> list every symbol matching regex and the functions referencing it (direct or via pointer)
//        "dec:<addr>"     -> decompile function containing addr
//        "callers:<addr>" -> list call sites of function at addr
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.util.*;
import java.util.regex.*;

public class Dump extends GhidraScript {
    String fn(Address a) { Function f = getFunctionContaining(a); return f == null ? "<nofunc>" : f.getName() + "@" + f.getEntryPoint(); }
    @Override public void run() throws Exception {
        ReferenceManager rm = currentProgram.getReferenceManager();
        DecompInterface di = null;
        for (String arg : getScriptArgs()) {
            if (arg.startsWith("syms:")) {
                Pattern p = Pattern.compile(arg.substring(5));
                SymbolIterator it = currentProgram.getSymbolTable().getAllSymbols(true);
                while (it.hasNext()) {
                    Symbol s = it.next();
                    if (!p.matcher(s.getName()).matches()) continue;
                    Set<String> out = new TreeSet<>();
                    for (Reference r : s.getReferences()) {
                        out.add(fn(r.getFromAddress()) + " @" + r.getFromAddress());
                        for (Reference r2 : rm.getReferencesTo(r.getFromAddress())) out.add("  via " + fn(r2.getFromAddress()) + " @" + r2.getFromAddress());
                    }
                    println("SYM " + s.getName() + " " + s.getAddress() + " " + out);
                }
            } else if (arg.startsWith("dec:")) {
                if (di == null) { di = new DecompInterface(); di.openProgram(currentProgram); }
                Address da = toAddr(arg.substring(4));
                Function f = getFunctionContaining(da);
                if (f == null) { disassemble(da); f = createFunction(da, null); }
                if (f == null) { println("no function at " + arg); continue; }
                DecompileResults res = di.decompileFunction(f, 60, monitor);
                println("DEC " + f.getName() + "\n" + (res.decompileCompleted() ? res.getDecompiledFunction().getC() : res.getErrorMessage()));
            } else if (arg.startsWith("callers:")) {
                Address a = toAddr(arg.substring(8));
                Set<String> out = new TreeSet<>();
                for (Reference r : rm.getReferencesTo(a)) out.add(fn(r.getFromAddress()) + " @" + r.getFromAddress() + " " + r.getReferenceType());
                println("CALLERS " + a + " " + out);
            }
        }
    }
}
