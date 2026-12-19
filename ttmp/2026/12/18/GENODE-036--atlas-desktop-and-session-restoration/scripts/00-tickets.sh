#!/bin/bash
set -e
export PATH=/home/manuel/.local/bin:/usr/local/bin:/usr/bin:/bin
docmgr doc add --ticket GENODE-036 --doc-type design-doc --title 'Intern guide to Atlas desktop and session restoration'
docmgr doc add --ticket GENODE-036 --doc-type reference --title 'Implementation diary'
for what in 'Design and deliver the intern guide' 'Implement and exercise the milestone' 'Publish the illustrated technical report';do docmgr task add --ticket GENODE-036 --text "$what";done
docmgr ticket create-ticket --ticket GENODE-037 --title 'Fleet application lifecycle and supervision' --topics genode
docmgr doc add --ticket GENODE-037 --doc-type design-doc --title 'Intern guide to Fleet application lifecycle and supervision'
docmgr doc add --ticket GENODE-037 --doc-type reference --title 'Implementation diary'
for what in 'Design and deliver the intern guide' 'Implement and exercise the milestone' 'Publish the illustrated technical report';do docmgr task add --ticket GENODE-037 --text "$what";done
docmgr ticket create-ticket --ticket GENODE-038 --title 'An in-guest JavaScript development workstation' --topics genode
docmgr doc add --ticket GENODE-038 --doc-type design-doc --title 'Intern guide to An in-guest JavaScript development workstation'
docmgr doc add --ticket GENODE-038 --doc-type reference --title 'Implementation diary'
for what in 'Design and deliver the intern guide' 'Implement and exercise the milestone' 'Publish the illustrated technical report';do docmgr task add --ticket GENODE-038 --text "$what";done
docmgr ticket create-ticket --ticket GENODE-039 --title 'Shared documents and file operations' --topics genode
docmgr doc add --ticket GENODE-039 --doc-type design-doc --title 'Intern guide to Shared documents and file operations'
docmgr doc add --ticket GENODE-039 --doc-type reference --title 'Implementation diary'
for what in 'Design and deliver the intern guide' 'Implement and exercise the milestone' 'Publish the illustrated technical report';do docmgr task add --ticket GENODE-039 --text "$what";done
docmgr ticket create-ticket --ticket GENODE-040 --title 'JavaScript system APIs and typed messaging' --topics genode
docmgr doc add --ticket GENODE-040 --doc-type design-doc --title 'Intern guide to JavaScript system APIs and typed messaging'
docmgr doc add --ticket GENODE-040 --doc-type reference --title 'Implementation diary'
for what in 'Design and deliver the intern guide' 'Implement and exercise the milestone' 'Publish the illustrated technical report';do docmgr task add --ticket GENODE-040 --text "$what";done
docmgr ticket create-ticket --ticket GENODE-041 --title 'Renderer sharing and selective presentation' --topics genode
docmgr doc add --ticket GENODE-041 --doc-type design-doc --title 'Intern guide to Renderer sharing and selective presentation'
docmgr doc add --ticket GENODE-041 --doc-type reference --title 'Implementation diary'
for what in 'Design and deliver the intern guide' 'Implement and exercise the milestone' 'Publish the illustrated technical report';do docmgr task add --ticket GENODE-041 --text "$what";done
