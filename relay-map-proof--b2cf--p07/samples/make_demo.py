"""原创试印样本，可重新生成。"""
import xml.etree.ElementTree as E
from pathlib import Path
r=E.Element('CourseData',xmlns='http://www.orienteering.org/datastandard/3.0',iofVersion='3.0',creator='Relay Proof · training example')
def node(parent,tag,text):
    n=E.SubElement(parent,tag)
    n.text=text
    return n
event=E.SubElement(r,'Event')
node(event,'Name','松岭林场春季接力')
race=E.SubElement(r,'RaceCourseData',raceNumber="1")
routes={'西叉 A':['S','31','42','36','90','F'],'东叉 B':['S','31','47','36','90','F'],'山脊':['S','54','57','90','F']}
for code in sorted({c for route in routes.values() for c in route}):
    n=E.SubElement(race,'Control',type={'S':'Start','F':'Finish'}.get(code,'Control'))
    node(n,'Id',code)
for name,seq in routes.items():
    c=E.SubElement(race,'Course')
    node(c,'Name',name)
    node(c,'CourseFamily','林缘' if name!='山脊' else '山脊')
    for code in seq:
        n=E.SubElement(c,'CourseControl', type={'S':'Start','F':'Finish'}.get(code,'Control'))
        node(n,'Control',code)
for bib,team,maps in [('101','北坡',['西叉 A','山脊','山脊','东叉 B']),('102','云杉',['东叉 B','山脊','山脊','西叉 A']),('103','赤松',['西叉 A','山脊','山脊','西叉 A']),('104','石径',['西叉 A','山脊','山脊','东叉 B'])]:
    t=E.SubElement(race,'TeamCourseAssignment')
    for k,v in [('BibNumber',bib),('TeamName',team),('ClassName','公开组')]: node(t,k,v)
    for (leg,order),name in zip([(1,1),(2,1),(2,2),(3,1)],maps):
        m=E.SubElement(t,'TeamMemberCourseAssignment')
        node(m,'Leg',str(leg))
        if leg==2: node(m,'LegOrder',str(order))
        node(m,'CourseName',name)
        node(m,'CourseFamily','林缘' if name!='山脊' else '山脊')
E.indent(r)
Path(__file__).with_name('pine-relay.xml').write_bytes(E.tostring(r,encoding='UTF-8',xml_declaration=True))
