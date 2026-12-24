// GENODE-067 trial 2: database.h of the guest, compiled for Linux. g++ -I repos/gems/experiments/services/include ... -lsqlite3
#include <database.h>
#include <iostream>
int main(int, char **argv) {
    Database d; std::string dir = argv[1];
    try { d.open((dir + "/notes.db").c_str());
        std::cout << d.run(R"X({"op":"check"})X") << "\n";
        std::cout << d.run(R"X({"op":"sdk","sql":"CREATE TABLE IF NOT EXISTS n(t TEXT); INSERT INTO n VALUES('private')","args":"{}","init":true})X", "fleet -> notebook -> call") << "\n";
        std::cout << d.run(R"X({"op":"sdk","sql":"SELECT json_quote(t) FROM n","args":"{}"})X", "fleet -> notebook -> call") << "\n";
        std::cout << d.run(R"X({"op":"sdk","sql":"ATTACH '/etc/x.db' AS o","args":"{}","init":true})X", "fleet -> tasks -> call") << "\n";
    } catch (int rc) { std::cout << "rc=" << rc << "\n"; }
}
