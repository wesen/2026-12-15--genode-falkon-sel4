#!/bin/bash
set -e
export PATH=/home/manuel/.local/bin:/usr/local/bin:/usr/bin:/bin
docmgr ticket create-ticket --ticket GENODE-043 --title 'Persistent application stores for Relay' --topics genode
docmgr ticket create-ticket --ticket GENODE-044 --title 'Streaming agent sessions with LunaRoute and Bling' --topics genode
docmgr ticket create-ticket --ticket GENODE-045 --title 'The Relay workbench on Sculpt' --topics genode
docmgr ticket create-ticket --ticket GENODE-046 --title 'Generated applications and isolated computation' --topics genode
docmgr ticket create-ticket --ticket GENODE-047 --title 'A programmable desktop with reviewed deployments' --topics genode
docmgr doc add --ticket GENODE-042 --doc-type design-doc --title 'Intern guide to Native HTML packages and the Relay document'
docmgr doc add --ticket GENODE-042 --doc-type reference --title 'Implementation diary'
for what in 'Design and deliver the intern guide' 'Implement and exercise the milestone' 'Publish the illustrated technical report';do docmgr task add --ticket GENODE-042 --text "$what";done
docmgr doc add --ticket GENODE-043 --doc-type design-doc --title 'Intern guide to Persistent application stores for Relay'
docmgr doc add --ticket GENODE-043 --doc-type reference --title 'Implementation diary'
for what in 'Design and deliver the intern guide' 'Implement and exercise the milestone' 'Publish the illustrated technical report';do docmgr task add --ticket GENODE-043 --text "$what";done
docmgr doc add --ticket GENODE-044 --doc-type design-doc --title 'Intern guide to Streaming agent sessions with LunaRoute and Bling'
docmgr doc add --ticket GENODE-044 --doc-type reference --title 'Implementation diary'
for what in 'Design and deliver the intern guide' 'Implement and exercise the milestone' 'Publish the illustrated technical report';do docmgr task add --ticket GENODE-044 --text "$what";done
docmgr doc add --ticket GENODE-045 --doc-type design-doc --title 'Intern guide to The Relay workbench on Sculpt'
docmgr doc add --ticket GENODE-045 --doc-type reference --title 'Implementation diary'
for what in 'Design and deliver the intern guide' 'Implement and exercise the milestone' 'Publish the illustrated technical report';do docmgr task add --ticket GENODE-045 --text "$what";done
docmgr doc add --ticket GENODE-046 --doc-type design-doc --title 'Intern guide to Generated applications and isolated computation'
docmgr doc add --ticket GENODE-046 --doc-type reference --title 'Implementation diary'
for what in 'Design and deliver the intern guide' 'Implement and exercise the milestone' 'Publish the illustrated technical report';do docmgr task add --ticket GENODE-046 --text "$what";done
docmgr doc add --ticket GENODE-047 --doc-type design-doc --title 'Intern guide to A programmable desktop with reviewed deployments'
docmgr doc add --ticket GENODE-047 --doc-type reference --title 'Implementation diary'
for what in 'Design and deliver the intern guide' 'Implement and exercise the milestone' 'Publish the illustrated technical report';do docmgr task add --ticket GENODE-047 --text "$what";done
