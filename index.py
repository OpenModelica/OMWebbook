# -*- coding: utf-8 -*-
"""
OMWebbook is a An OpenModelica interactive notebook online. The Webbook is generated
with the help of Flask framework.
"""

__license__ = """
 This file is part of OpenModelica.

 Copyright (c) 1998-CurrentYear, Open Source Modelica Consortium (OSMC),
 c/o Linköpings universitet, Department of Computer and Information Science,
 SE-58183 Linköping, Sweden.

 All rights reserved.

 THIS PROGRAM IS PROVIDED UNDER THE TERMS OF THE BSD NEW LICENSE OR THE
 GPL VERSION 3 LICENSE OR THE OSMC PUBLIC LICENSE (OSMC-PL) VERSION 1.2.
 ANY USE, REPRODUCTION OR DISTRIBUTION OF THIS PROGRAM CONSTITUTES
 RECIPIENT'S ACCEPTANCE OF THE OSMC PUBLIC LICENSE OR THE GPL VERSION 3,
 ACCORDING TO RECIPIENTS CHOICE.

 The OpenModelica software and the OSMC (Open Source Modelica Consortium)
 Public License (OSMC-PL) are obtained from OSMC, either from the above
 address, from the URLs: http://www.openmodelica.org or
 http://www.ida.liu.se/projects/OpenModelica, and in the OpenModelica
 distribution. GNU version 3 is obtained from:
 http://www.gnu.org/copyleft/gpl.html. The New BSD License is obtained from:
 http://www.opensource.org/licenses/BSD-3-Clause.

 This program is distributed WITHOUT ANY WARRANTY; without even the implied
 warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE, EXCEPT AS
 EXPRESSLY SET FORTH IN THE BY RECIPIENT SELECTED SUBSIDIARY LICENSE
 CONDITIONS OF OSMC-PL.

 Author : Arunkumar Palanisamy, arunkumar.palanisamy@liu.se
"""

from flask import Flask, jsonify, render_template, request,current_app
import os
import sys
import numpy
from numpy import array
import shutil
from OMPython import OMCSessionZMQ
import tempfile
import re
import subprocess
import time
app = Flask(__name__)
app.secret_key = 'c\x9e\xdf\xf4\xfc\x15\x84A\xc3\xda\x8d\xdf\xbd\x10\x07\x88C\x10L\xff\xc6h&\n'

# One entry per browser page, keyed by the sid from evalnotebook.js. Not kept in
# the Flask session cookie, because all tabs of a browser share that cookie.
sessionobj={}

# A page that is closed without sending /deletesession (browser crash, tab killed
# on a phone) leaves its omc running; stop sessions not used for this long.
SESSION_IDLE_TIMEOUT=2*60*60

def newsession(sid):
    tmpdir=tempfile.mkdtemp()
    omc=OMCSessionZMQ()
    # os.chdir would change the folder of all gunicorn threads
    omc.sendExpression('cd("' + tmpdir.replace('\\', '/') + '")')
    sess={'omc': omc, 'tmpdir': tmpdir, 'resultfile': '', 'lastused': time.time()}
    sessionobj[sid]=sess
    return sess

def stopsession(sid):
    sess=sessionobj.pop(sid, None)
    if sess is not None:
        # Stop omc now: after some results OMPython keeps the session
        # object referenced, so omc would not stop when it is released.
        sess['omc'].omc_process.__del__()
        shutil.rmtree(sess['tmpdir'],True)

def stopidlesessions():
    now=time.time()
    for sid, sess in list(sessionobj.items()):
        if now - sess['lastused'] > SESSION_IDLE_TIMEOUT:
            stopsession(sid)

def getomcversion():
    try:
        return subprocess.run(['omc', '--version'], capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ''

omcversion=getomcversion()

@app.route('/')
def index():
    return render_template('Top.html', omcversion=omcversion)

@app.route('/DrModelica', methods=['GET','POST'])
def DrModelica():
    #if request.method == 'POST':
        # do stuff when the form is submitted
        # redirect to end the POST handling
        # the redirect can be to the same route or somewhere else
        # return redirect(url_for('index'))
    # show the form, it wasn't submitted
    return render_template('index.html', omcversion=omcversion)

@app.route('/SMEHV', methods=['GET','POST'])
def SMEHV():
    #if request.method == 'POST':
        # do stuff when the form is submitted
        # redirect to end the POST handling
        # the redirect can be to the same route or somewhere else
        # return redirect(url_for('index'))
    # show the form, it wasn't submitted
    return render_template('Massimo/SMEHV.html')

@app.route('/evalexpression', methods=['POST'])
def evalexpression():
    try:
        text_content=request.form['input']
        div_content =request.form['output']
        sidcheck=request.form['sid']
        #print(text_content)
        #print(sidcheck)
        # the session of a page left open past the timeout was stopped; start a new one
        sess=sessionobj.get(sidcheck) or newsession(sidcheck)
        sess['lastused']=time.time()
        stopidlesessions()
        msg=eval(text_content,div_content,sess)
        sess['lastused']=time.time()
        return "\n".join(msg)
    except:
        return "failed"

@app.route('/createsession', methods=['POST'])
def createsession():
        ## Create a new omc session for the users and allot a seperate working directory for the session ##
        stopidlesessions()
        newsession(request.form['sid'])
        return "success"

@app.route('/deletesession', methods=['POST'])
def deletesession():
       ## delete the omc object and process when the user leaves the browser ##
       stopsession(request.form['sid'])
       return "deleted"


def eval(var1, var2, sess):
    #run the evaluations in temp directory  ##
    omc = sess['omc']
    msg = []
    x1 = var1.split('#')
    y1 = var2.split(',')
    x = list(filter(None, x1))
    y = list(filter(None, y1))
    for i in range(len(x)):
        z = '\n'.join(x[i].splitlines())
        z1 = re.sub(r'\s+', '', z) ## remove all spaces in the string
        simcommand = z1.replace(' ', '').startswith('simulate(')
        plotcommand = z1.replace(' ', '').startswith('plot(')
        plotparametriccommand = z1.replace(' ', '' ).startswith('plotParametric(')

        if simcommand == True:
            # # look for comments in the string
            s = remove_comments(z1)
            sim = s.replace(' ', '').startswith('simulate(') and s.replace(' ', '').endswith(')')
            if sim == True:
                try:
                    s = omc.sendExpression(z1)
                    name = s['resultFile']
                    addmsg = s['messages']
                    if name != '':
                        sess['resultfile'] = name
                        tempres = ''.join(['Simulation Success: Temp/', os.path.basename(name)])
                        divcontent = ' '.join(['<div id=' + y[i] + '>','<b>', str(tempres), '</b>', '</div>'])
                    else:
                        error = omc.sendExpression('getErrorString()')
                        finalmsg = error + addmsg
                        divcontent = ' '.join(['<div id=' + y[i]+ ' align="justify" >', '<b>',str(finalmsg), '</b>', '</div>'])
                except:
                    divcontent = ' '.join(['<div id=' + y[i] + '>','<b>', 'failed()', '</b>', '</div>'])

                msg.append(divcontent)
            else:
                try:
                    l = omc.sendExpression(z)
                except:
                    # l="failed()"
                    l = omc.sendExpression(z, parsed=False)
                divcontent = ' '.join(['<div id=' + y[i] + '>', '<b>',str(l).replace('<', '&lt;').replace('>', '&gt;'), '</b>', '</div>'])
                msg.append(divcontent)
        elif plotparametriccommand == True:
            p = remove_comments(z1)
            pltpar = p.replace(' ', '').startswith('plotParametric(') and p.replace(' ', '').endswith(')')
            if pltpar == True:
                l1 = p.replace(' ', '')
                l = l1[0:-1]
                plotvar = l[15:].replace('{', '').replace('}', '')
                divcontent = ' '.join(['<div id=' + y[i] + '>'])
                msg.append(divcontent)
                plotdivid = y[i]
                # print('plotparm',plotvar)
                plotgraph(plotvar, plotdivid, sess, msg, 'plotParametric')
            else:
                try:
                    l = omc.sendExpression(z)
                except:
                    # l="failed()"
                    l = omc.sendExpression(z, parsed=False)
                divcontent = ' '.join(['<div id=' + y[i] + '>', '<b>',str(l).replace('<', '&lt;').replace('>', '&gt;'), '</b>', '</div>'])
                msg.append(divcontent)
        elif plotcommand == True:
            p = remove_comments(z1)
            plt = p.replace(' ', '').startswith('plot(') and p.replace(' ', '').endswith(')')
            if plt == True:
                l1 = p.replace(' ', '')
                l = l1[0:-1]
                plotvar = l[5:].replace('{', '').replace('}', '')
                divcontent = ' '.join(['<div id=' + y[i] + '>'])
                msg.append(divcontent)
                plotdivid = y[i]
                plotgraph(plotvar, plotdivid, sess, msg, 'plot')
            else:
                try:
                    l = omc.sendExpression(z)
                except:
                    # l="failed()"
                    l = omc.sendExpression(z, parsed=False)
                divcontent = ' '.join(['<div id=' + y[i] + '>', '<b>',str(l).replace('<', '&lt;').replace('>', '&gt;'), '</b>', '</div>'])
                msg.append(divcontent)
        else:
            try:
                l = omc.sendExpression(z)
            except:
                # l="failed()"
                l = omc.sendExpression(z, parsed=False)
            divcontent = ' '.join(['<div id=' + y[i] + '>', '<b>',str(l).replace('<', '&lt;').replace('>', '&gt;'), '</b>','</div>'])
            msg.append(divcontent)
    return msg


def remove_comments(text):
    """ remove c-style comments.
        text: blob of text with comments (can include newlines)
        returns: text with comments removed
    """
    pattern = r"""
                            ##  --------- COMMENT ---------
           /\*              ##  Start of /* ... */ comment
           [^*]*\*+         ##  Non-* followed by 1-or-more *'s
           (                ##
             [^/*][^*]*\*+  ##
           )*               ##  0-or-more things which don't start with /
                            ##    but do end with '*'
           /                ##  End of /* ... */ comment
         |                  ## OR it is a line comment with //
          \s*//.*           ## Single line comment
         |                  ##  -OR-  various things which aren't comments:
           (                ##
                            ##  ------ " ... " STRING ------
             "              ##  Start of " ... " string
             (              ##
               \\.          ##  Escaped char
             |              ##  -OR-
               [^"\\]       ##  Non "\ characters
             )*             ##
             "              ##  End of " ... " string
           |                ##  -OR-
                            ##
                            ##  ------ ' ... ' STRING ------
             '              ##  Start of ' ... ' string
             (              ##
               \\.          ##  Escaped char
             |              ##  -OR-
               [^'\\]       ##  Non '\ characters
             )*             ##
             '              ##  End of ' ... ' string
           |                ##  -OR-
                            ##
                            ##  ------ ANYTHING ELSE -------
             .              ##  Anything other char
             [^/"'\\]*      ##  Chars which doesn't start a comment, string
           )                ##    or escape
    """

    regex = re.compile(pattern, re.VERBOSE|re.MULTILINE|re.DOTALL)
    noncomments = [m.group(2) for m in regex.finditer(text) if m.group(2)]

    return "".join(noncomments)


def plotgraph(plotvar, divid, sess, msg, command):
    # Function to handle plotting in browser ##
    omc = sess['omc']
    if sess['resultfile'] != '':
        res = sess['resultfile']
        try:
            if command == 'plotParametric':
                readResult = omc.sendExpression('readSimulationResult("' + os.path.basename(res) + '",{' + plotvar + '})')
                scaledxrange = '[' + str(min(readResult[0])) + ',' + str(max(readResult[0])) + ']'
                plotlabels = []
            else:
                readResult = omc.sendExpression('readSimulationResult("'+ os.path.basename(res) + '",{time,' + plotvar + '})')
                plotlabels = ['Time']

            omc.sendExpression('closeSimulationResultFile()')

            exp = r'(\s?,\s?)(?=[^\[]*\])|(\s?,\s?)(?=[^\(]*\))'
            subexp = re.sub(exp, '$#', plotvar)

            plotvalsplit = subexp.split(',')
            for z in range(len(plotvalsplit)):
                val = plotvalsplit[z].replace('$#', ',')
                plotlabels.append(val)

            plots = []
            for i in range(len(readResult)):
                x = readResult[i]
                d = []
                for z in range(len(x)):
                    tu = x[z]
                    d.append((tu, ))
                plots.append(d)

            n = numpy.array(plots)
            numpy.set_printoptions(threshold=numpy.inf)
            dygraph_array = repr(numpy.hstack(n)).replace('array', ' ').replace('(', ' ').replace(')', ' ')

            if command == 'plotParametric':
                dygraphoptions = ' '.join(['{',
                    'legend:"always",',
                    'dateWindow:',
                    scaledxrange,
                    ',',
                    'labels:',
                    str(plotlabels),
                    '}',
                    ])
            else:
                dygraphoptions = ' '.join(['{', 'legend:"always",', 'labels:', str(plotlabels), '}'])

            data = ''.join([
                '<script type="text/javascript"> g = new Dygraph(document.getElementById('
                     + '"' + str(divid) + '"' + '),',
                str(dygraph_array),
                ',',
                dygraphoptions,
                ')',
                '</script>',
                ])
            divcontent = '\n'.join([str(data), '</div>'])
            msg.append(divcontent)
        except Exception as e:
            error = omc.sendExpression('getErrorString()')
            if not error:
                divcontent = ''.join(['<b>', str(e), '</b>', '</div>'])
            else:
                divcontent = ''.join(['<b>', error, '</b>', '</div>'])
            msg.append(divcontent)
    else:
        divcontent = ''.join(['<b>', 'No result File Generated', '</b>', '</div>'])
        msg.append(divcontent)


if __name__ == '__main__':
    #app.run(debug=True,use_reloader=True)
    app.run(host='0.0.0.0')
