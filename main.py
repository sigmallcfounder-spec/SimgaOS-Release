import kernel
import dotenv
import threading
import datetime
import time
import os

terminal = kernel.Terminal()
terminal.clear_screen()
terminal.print('Loading SigmaOS')

exit_code = 1

start_time = datetime.datetime.now()

terminal.print(f"System started at {start_time}")

kernel_options = dotenv.dotenv_values()

def get_option(key):
    try: return kernel_options['verbose']
    except KeyError: return None

def verbose_print(text):
    if get_option('verbose'):
        terminal.print(text)

filesystem = kernel.FileSystem('./root')

verbose_print('loaded filesystem')

def clock_thread():
    global active
    terminal.clear()
    while active and run:
        now = datetime.datetime.now()
        terminal.clear()
        terminal.print(f"{now.time().hour}:{now.time().minute}")
        time.sleep(60 - now.second - now.microsecond / 1000000)

def clock():
    global active
    active = True
    threading.Thread(target=clock_thread).start()
    time.sleep(1)
    kernel.flush_keyqueue()
    kernel.key_queue.get()
    active = False
    return

def end_session():
    global run, exit_code
    exit_code = 0
    run = False

process = True


class Shell():
    def cd(self, directory:str):
        self.cwd = filesystem.path(str(self.cwd) + '/' + directory)

    def exit(self):
        global process

        self.in_terminal = False
        self.terminal.enabled = False
        process = True
    
    def run(self):
        self.in_terminal = True
        while run and self.in_terminal:
            try:
                self.do(self.terminal.input(f'{str(self.cwd)[len(str(filesystem.root)) + 1:]}> '))
            except Exception as e: self.terminal.print(e)
    def __init__(self, enabled:bool = True):
        global process
        
        process = False
        self.terminal = kernel.Terminal(enabled)
        self.cwd = '/'
        self.in_terminal = True
        self.commands = {
            'cd':self.cd,
            'read':filesystem.read,
            'write':filesystem.write,
            'exit':self.exit
        }
        self.run()

    def do_raw(self, cmd:str):
        cmd_split = cmd.split(' ')
        return self.commands[cmd_split[0]](*cmd_split[1:])

    def do(self, cmd:str):
        cmd_split = cmd.split(' ')
        command = cmd_split[0]
        options = cmd_split[1:]
        try:
            for i, o in enumerate(options):
                match o:
                    case '>':
                        finished = self.do_raw(command + ' '.join(options[:-i]))
                        try:
                            filesystem.write(str(self.cwd) + '/' + o, finished.encode())
                            self.terminal.print('wrote to file:',finished)
                            return finished
                        except FileNotFoundError:
                            self.terminal.print('invalid file')
                            return None

                    case '<':
                        try:
                            finished = self.do_raw(command + ' '.join(options[:-i]) + filesystem.read(str(self.cwd) + '/' + o))
                            self.terminal.print(finished)
                            return finished
                        except FileNotFoundError:
                            self.terminal.print('invalid file')
                            return None

            finished = self.do_raw(command + ' '.join(options))
            self.terminal.print(finished)
            return finished
        except TypeError as e:
            self.terminal.print(e)
            return None     
    
def open_shell():
    Shell(True)
    terminal.enabled = False


options = {
    't':'Open terminal',
    'e':'End session',
    'c':'Open clock',
    'l':'Open app library (WIP)'
}

actions = {
    'e':end_session,
    'c':clock,
    't':open_shell
}

run = True
while run:
    if process:
        selected = terminal.option('>>', options)
    
        try: actions[selected]()
        except KeyError: pass

kernel.flush_keyqueue()
terminal.clear()
terminal.print(f'exiting with code {exit_code}')

quit(exit_code)
